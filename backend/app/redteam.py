"""Red Team: find inputs that break the student's code. Report them, never the fix.

Tests come from three places:
  llm    - targeted inputs for each assumption the model spotted in the code
  edge   - our own: gen.py at n=1 and n=2, plus any edge_*.txt in the problem folder
  stress - 200 random small tests, shrunk to the smallest failing input

Everything goes through the validator first. A model-written input that violates the constraints
would be a fake "break", and showing one of those in front of judges would kill the whole pitch.
"""
import logging
from concurrent.futures import ThreadPoolExecutor

from . import llm, problems, usercode
from .stress import WORKERS, Judge, compile_user, stress

log = logging.getLogger("spar.redteam")

CATEGORIES = {"boundary", "overflow", "ordering", "reset", "complexity", "other"}
MAX_LLM_TESTS = 16
MAX_SHOWN_INPUT = 20_000  # chars; a 2e5-element overflow test is still sent, just clipped for display

# What wrong belief each non-LLM test is aimed at, so every row in the UI says why it exists
EDGE_TARGET = "Assumes the input is never at its smallest (n = 1 or n = 2)"
EDGE_FILE_TARGET = "Hand-picked extreme case ({name})"
STRESS_TARGET = "Assumes the answer matches the brute force on every small random input (shrunk to the smallest failure)"


def run(problem_id: str, code: str) -> dict:
    p = problems.load(problem_id)
    code = usercode.clean(code)
    user_bin = compile_user(code)  # CompileError bubbles up to the route
    judge = Judge(p.dir, p.time_limit_ms)

    warnings = []
    assumptions, llm_tests = [], []
    try:
        assumptions, llm_tests = _ask_model(p, code)
    except llm.LLMError as e:
        # still worth returning edge + stress results without the model
        log.warning("red team LLM failed: %s", e)
        warnings.append("Assumption analysis is unavailable right now; showing generated tests only.")

    candidates = llm_tests + _edge_inputs(judge, p)

    with ThreadPoolExecutor(WORKERS) as pool:
        valid = list(pool.map(lambda t: judge.is_valid(t["input"]), candidates))
    dropped = sum(1 for v in valid if not v)
    candidates = [t for t, ok in zip(candidates, valid) if ok]
    candidates = _dedupe(candidates)

    with ThreadPoolExecutor(WORKERS) as pool:
        cases = list(pool.map(lambda t: judge.check(user_bin, t["input"]), candidates))

    described = {a["id"]: a["description"] for a in assumptions}
    tests = []
    for t, case in zip(candidates, cases):
        if case is None:
            continue
        targets = described.get(t["assumption_id"]) or t.get("targets") or "Other suspicious input from the code review"
        tests.append(_test_row(t["assumption_id"], t["source"], case.to_dict(), targets))

    st = stress(p.dir, code, n_tests=200, max_n=8, time_limit_ms=p.time_limit_ms)
    if st["failure"]:
        f = st["failure"]
        if not any(_same(f["input"], t["input"]) for t in tests):
            tests.append(_test_row("stress", "stress", f, STRESS_TARGET))

    broken_ids = {t["assumption_id"] for t in tests if t["broke"]}
    for a in assumptions:
        a["confirmed"] = a["id"] in broken_ids

    # broken ones first, the frontend shows them as the headline
    tests.sort(key=lambda t: not t["broke"])
    return {
        "assumptions": assumptions,
        "tests": tests,
        "summary": {
            "total": len(tests),
            "broken": sum(t["broke"] for t in tests),
            "invalid_dropped": dropped,
            "stress_tests_run": st["tests_run"],
        },
        "warnings": warnings,
    }


def _ask_model(p: problems.Problem, code: str):
    data = llm.call_json(
        "redteam",
        {
            "statement": p.statement,
            "constraints": p.constraints,
            "code_with_line_numbers": llm.number_lines(code),
        },
        required=("assumptions", "tests"),
    )

    assumptions = []
    for i, a in enumerate(data.get("assumptions") or [], 1):
        if not isinstance(a, dict) or not a.get("description"):
            continue
        cat = str(a.get("category", "other")).lower()
        assumptions.append({
            "id": str(a.get("id") or f"a{i}"),
            "description": str(a["description"]).strip(),
            "line": _int_or_none(a.get("line")),
            "category": cat if cat in CATEGORIES else "other",
        })

    known = {a["id"] for a in assumptions}
    tests = []
    for t in (data.get("tests") or [])[:MAX_LLM_TESTS]:
        if not isinstance(t, dict) or not isinstance(t.get("input"), str) or not t["input"].strip():
            continue
        aid = str(t.get("assumption_id", ""))
        tests.append({
            "assumption_id": aid if aid in known else "other",
            "input": _normalise_input(t["input"]),
            "source": "llm",
        })
    return assumptions, tests


def _edge_inputs(judge: Judge, p: problems.Problem) -> list[dict]:
    out = []
    for max_n in (1, 2):
        for seed in (1, 2, 3):
            try:
                out.append({"assumption_id": "edge", "input": judge.generate(seed, max_n), "source": "edge",
                            "targets": EDGE_TARGET})
            except Exception as e:  # a bad generator shouldn't sink the whole report
                log.warning("edge gen failed: %s", e)
                break
    for f in sorted(p.dir.glob("edge_*.txt")):
        out.append({"assumption_id": "edge", "input": _normalise_input(f.read_text()), "source": "edge",
                    "targets": EDGE_FILE_TARGET.format(name=f.stem.removeprefix("edge_").replace("_", " "))})
    return out


def _test_row(assumption_id: str, source: str, case: dict, targets: str = "") -> dict:
    inp = case["input"]
    row = {
        "assumption_id": assumption_id,
        "targets": targets,
        "input": inp if len(inp) <= MAX_SHOWN_INPUT else inp[:MAX_SHOWN_INPUT] + "\n...",
        "expected": case["expected"][:2000],
        "got": case["got"][:2000],
        "verdict": case["verdict"],
        "broke": case["broke"],
        "source": source,
    }
    if len(inp) > MAX_SHOWN_INPUT:
        row["input_truncated"] = True
    return row


def _normalise_input(s: str) -> str:
    # models love "\\n" escapes and missing final newlines
    if "\n" not in s and "\\n" in s:
        s = s.replace("\\n", "\n")
    return s.strip("\n") + "\n"


def _same(a: str, b: str) -> bool:
    return a.split() == b.split()


def _dedupe(tests: list[dict]) -> list[dict]:
    seen, out = set(), []
    for t in tests:
        key = tuple(t["input"].split())
        if key not in seen:
            seen.add(key)
            out.append(t)
    return out


def _int_or_none(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None
