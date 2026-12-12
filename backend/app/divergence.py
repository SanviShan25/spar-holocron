"""Divergence Coach: point at the line where the reasoning went wrong and ask ONE question.

The ref solution goes to the model as hidden context so it can tell *where* the student diverged,
which makes leaking it the main risk. Anything that looks like code is rejected and retried once
with a stricter instruction; if the model still can't help itself we refuse rather than leak.
"""
import logging
import re

from . import llm, problems, usercode
from .stress import compile_user, stress

log = logging.getLogger("spar.divergence")

REQUIRED = ("divergence_line", "wrong_decision", "question")

_CODE_SIGNS = [
    re.compile(p)
    for p in (
        r"```",
        r"#\s*include",
        r"\b(for|while|if|switch)\s*\(",
        r"\b(int|long long|vector<|std::|cout|cin|return)\b.*[;{]",
        r"[a-zA-Z_]\w*\s*(\+\+|--|\+=|-=|\*=)",
        r"\{\s*$",
    )
]

STRICT = (
    "IMPORTANT: your previous answer contained code or code-like syntax. Answer again in plain "
    "English only: no code, no semicolons, no braces, no C++ keywords or expressions. "
    "The question must be a single short sentence ending with '?'."
)


class LeakedCode(llm.LLMError):
    pass


def run(problem_id: str, wrong_code: str, failing_input: str | None = None) -> dict:
    p = problems.load(problem_id)
    code = usercode.clean(wrong_code)
    n_lines = code.count("\n")

    if not failing_input:
        failing_input = _find_failing_input(p, code)

    ref_path = p.file("ref.cpp")
    variables = {
        "statement": p.statement,
        "ref_solution_hidden": ref_path.read_text() if ref_path.exists() else "(not available)",
        "wrong_code_with_line_numbers": llm.number_lines(code),
        "failing_input": (failing_input or "(none found)")[:3000],
    }

    try:
        out = _ask(variables, n_lines)
        if out is None:
            out = _ask(variables, n_lines, extra=STRICT)
    except LeakedCode:
        raise
    except llm.LLMError as e:
        # no network and nothing cached: fall back to the hand-written pattern rules
        out = _offline(code)
        if out is None:
            raise
        log.info("divergence answered offline: %s", e)
    if out is None:
        raise LeakedCode("the coach kept answering with code; refusing to show it")

    out["failing_input"] = failing_input or None
    return out


def _ask(variables: dict, n_lines: int, extra: str = "") -> dict | None:
    data = llm.call_json("divergence", variables, required=REQUIRED, extra=extra)
    question = str(data.get("question", "")).strip()
    decision = str(data.get("wrong_decision", "")).strip()

    if not question or looks_like_code(decision) or looks_like_code(question) or ";" in question:
        log.info("divergence answer rejected as code-like: %r / %r", decision, question)
        return None

    line = data.get("divergence_line")
    try:
        line = int(line)
    except (TypeError, ValueError):
        line = None
    if line is not None and not 1 <= line <= max(n_lines, 1):
        line = None  # model pointed at a line that doesn't exist; better no arrow than a wrong one

    return {"divergence_line": line, "wrong_decision": decision, "question": question}


def _offline(code: str) -> dict | None:
    """The personal-lint rules already point at a line and ask a question without giving the fix,
    which is exactly the coach's contract. Much blunter than the model, but it works on a plane."""
    from .growth.genome import precheck  # local import: growth depends on the engine, not the reverse

    warnings = precheck({"genome": []}, code)["warnings"]
    if not warnings:
        return None
    w = warnings[0]
    question = w["message"].replace("`", "")
    if looks_like_code(question):
        return None
    return {
        "divergence_line": w["line"],
        "wrong_decision": OFFLINE_DECISION.get(w["category"], "Something on this line only works for some inputs."),
        "question": question,
        "source": "offline",
    }


OFFLINE_DECISION = {
    "overflow": "A value that keeps growing is stored in a type that may be too small for it.",
    "reset_multitest": "State that lives outside the test-case loop is reused by the next test.",
    "boundary": "The code assumes there is always at least one iteration or one pair to look at.",
    "complexity": "The work done here grows faster than the constraints allow.",
    "uninitialized": "A variable is used before it was given a starting value.",
    "off_by_one": "A loop bound goes one step past the data.",
    "wrong_greedy": "A greedy choice is taken without checking it is always optimal.",
    "io_format": "Output is flushed far more often than it needs to be.",
}


def looks_like_code(text: str) -> bool:
    return any(p.search(text) for p in _CODE_SIGNS)


def _find_failing_input(p: problems.Problem, code: str) -> str | None:
    """Quick stress run (no LLM) so the coach has a concrete counterexample to reason about."""
    try:
        compile_user(code)
        res = stress(p.dir, code, n_tests=100, max_n=8, time_limit_ms=p.time_limit_ms, shrink_seeds=40)
    except Exception as e:  # a missing counterexample shouldn't stop the coach
        log.info("no failing input for divergence: %s", e)
        return None
    return res["failure"]["input"] if res["failure"] else None


def pick_failing_input(redteam_result: dict) -> str | None:
    """Which Red Team input to hand the coach. The frontend must use the same rule
    (first broken test whose input wasn't truncated) or the DEMO_MODE cache will miss."""
    for t in redteam_result.get("tests", []):
        if t.get("broke") and not t.get("input_truncated"):
            return t["input"]
    return None
