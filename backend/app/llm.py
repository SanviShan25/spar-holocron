"""OpenAI JSON calls with a disk cache.

Every response is written to .cache/llm/<sha256>.json, and a cached answer is always served
(whatever DEMO_MODE says), so the demo and the free-tier server never wait on the model twice.
LLM_REFRESH=1 skips the cache (scripts/warm_cache.py --refresh). LLM_RATE_LIMIT_RETRIES=n makes a
429 wait and retry up to n times (the warm script sets it; the live server fails fast instead).

Prompts live in /prompts/<name>.md (owned by C) and use {{variable}} placeholders. Until a prompt
file exists we fall back to the short built-in versions at the bottom of this file.
"""
import hashlib
import json
import logging
import os
import re
import time

from .paths import LLM_CACHE, PROMPTS

log = logging.getLogger("spar.llm")

SYSTEM = (
    "You are part of SPAR, a training tool for competitive programmers. "
    "Reply with a single JSON object and nothing else."
)


class LLMError(Exception):
    pass


class NotPrecomputed(Exception):
    """DEMO_MODE=1 and the heavy result (Setter matrix, Mutator variant) isn't precomputed: refuse
    instead of running it, so a small free-tier server never falls over mid-demo."""


# counters for scripts/warm_cache.py (cache hits, model calls, failed calls)
stats = {"hits": 0, "calls": 0, "errors": 0}


def demo_mode() -> bool:
    return os.environ.get("DEMO_MODE", "0").strip() in ("1", "true", "yes")


def model_name() -> str:
    return os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


_client = None


def _get_client():
    global _client
    if _client is None:
        if not os.environ.get("OPENAI_API_KEY"):
            raise LLMError("OPENAI_API_KEY is not set (and nothing cached for this request)")
        from openai import OpenAI

        _client = OpenAI(timeout=90, max_retries=2)
    return _client


def load_prompt(name: str) -> str:
    path = PROMPTS / f"{name}.md"
    if path.is_file():
        return path.read_text()
    if name in FALLBACK_PROMPTS:
        return FALLBACK_PROMPTS[name]
    raise LLMError(f"no prompt named '{name}'")


def render(template: str, variables: dict) -> str:
    def sub(m):
        key = m.group(1)
        if key not in variables:
            # loud failure beats silently sending "{{constraints}}" to the model
            raise LLMError(f"prompt needs '{key}' but it wasn't provided")
        v = variables[key]
        return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)

    return re.sub(r"\{\{\s*(\w+)\s*\}\}", sub, template)


def _cache_path(prompt: str):
    key = hashlib.sha256(f"{model_name()}\n{prompt}".encode()).hexdigest()
    return LLM_CACHE / f"{key}.json"


def call_json(prompt_name: str, variables: dict, required: tuple = (), extra: str = "") -> dict:
    """Render prompts/<prompt_name>.md, ask the model, return the parsed JSON object.

    `required` lists top-level keys that must be present; anything missing counts as a bad
    response and triggers the one retry. `extra` is appended to the prompt (used for the
    "you returned code, try again" style corrections), and is part of the cache key.
    """
    prompt = render(load_prompt(prompt_name), variables)
    if extra:
        prompt += "\n\n" + extra
    path = _cache_path(prompt)

    if path.exists() and os.environ.get("LLM_REFRESH", "0") != "1":
        try:
            data = json.loads(path.read_text())["response"]
            stats["hits"] += 1
            return data
        except (ValueError, KeyError):
            pass  # corrupt cache entry, just call the model again

    stats["calls"] += 1
    try:
        data = _ask(prompt, required)
    except LLMError:
        stats["errors"] += 1
        raise

    LLM_CACHE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"prompt_name": prompt_name, "model": model_name(), "response": data}, indent=1))
    os.replace(tmp, path)
    return data


def _ask(prompt: str, required: tuple) -> dict:
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    last_err = ""
    for attempt in range(2):
        resp = _create(messages)

        text = resp.choices[0].message.content or ""
        try:
            data = json.loads(text)
            if not isinstance(data, dict):
                raise ValueError("top level is not an object")
            missing = [k for k in required if k not in data]
            if missing:
                raise ValueError(f"missing keys: {', '.join(missing)}")
            return data
        except ValueError as e:
            last_err = str(e)
            log.warning("bad JSON from model (attempt %d): %s", attempt + 1, last_err)
            messages += [
                {"role": "assistant", "content": text[:4000]},
                {"role": "user", "content": f"That was not valid for the schema ({last_err}). "
                                            "Return the corrected JSON object only."},
            ]
    raise LLMError(f"model returned invalid JSON twice ({last_err})")


def _create(messages):
    retries = int(os.environ.get("LLM_RATE_LIMIT_RETRIES", "0") or 0)
    for i in range(retries + 1):
        try:
            return _get_client().chat.completions.create(
                model=model_name(),
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.2,
            )
        except LLMError:
            raise
        except Exception as e:  # network, auth, rate limit... the caller only needs to know it failed
            limited = getattr(e, "status_code", None) == 429 or "429" in str(e)[:300]
            if limited and i < retries:
                wait = min(90, 15 * 2 ** i)
                log.warning("rate limited (429), waiting %ds before retry %d/%d", wait, i + 1, retries)
                time.sleep(wait)
                continue
            raise LLMError(f"OpenAI request failed: {type(e).__name__}: {str(e)[:200]}") from e


def number_lines(code: str) -> str:
    lines = code.splitlines()
    width = len(str(len(lines)))
    return "\n".join(f"{i:>{width}} | {ln}" for i, ln in enumerate(lines, 1))


# Minimal stand-ins until C's prompts land in /prompts. Same variables, same output schema.
FALLBACK_PROMPTS = {
    "redteam": """\
You are a red-team tester for competitive programming solutions. You never fix code.

Problem statement:
{{statement}}

Constraints:
{{constraints}}

Student code (with line numbers):
{{code_with_line_numbers}}

1. List the hidden assumptions this code makes that the constraints do not guarantee
   (e.g. n >= 2, the sum fits in int, input is sorted, state is reset between test cases).
2. For each assumption, write 1-2 complete stdin inputs that would break the code if the
   assumption is wrong. Inputs MUST respect the constraints exactly. Keep them small unless
   size itself is the point (overflow, complexity).

Return JSON:
{"assumptions":[{"id":"a1","description":"...","line":12,"category":"boundary|overflow|ordering|reset|complexity|other"}],
 "tests":[{"assumption_id":"a1","input":"<full stdin>"}]}
Do not include any corrected code or hints on how to fix it.""",
    "mutator": """\
You design new competitive programming problems.

Base problem:
{{base_statement}}

Base problem micro-skills: {{base_skills}}
Target micro-skill: {{weak_skill}} ({{weak_skill_description}})

Write a NEW, original problem (not a reskin with identical logic) whose key insight is exactly
{{weak_skill}}, at a similar difficulty. Single test per input. Provide:
- ref_cpp: correct, efficient C++17 solution
- brute_cpp: obviously-correct brute force for tiny inputs (n <= 8)
- gen_py: run as `python3 gen.py <seed> <max_n>`, prints ONE valid input, deterministic per seed
  (use random.Random(seed)). n must not exceed max_n, and must not exceed the constraints either
  (max_n can be larger than the limit: clamp). Vary sizes and values, include small edge cases.
- validator_py: reads stdin, exits 0 if the input satisfies the constraints, 1 otherwise

Return JSON:
{"title":"...","statement":"markdown with Input, Output, Constraints and one example",
 "constraints":"...","skill_targeted":"{{weak_skill}}",
 "ref_cpp":"...","brute_cpp":"...","gen_py":"...","validator_py":"..."}""",
    "divergence": """\
You are a Socratic coach for competitive programming. You NEVER write code and never reveal
the solution.

Problem:
{{statement}}

Reference solution (hidden from the student, for your understanding only - never quote it):
{{ref_solution_hidden}}

Student's wrong code (with line numbers):
{{wrong_code_with_line_numbers}}

A failing input (may be empty):
{{failing_input}}

Find the single line where the student's reasoning first diverges from a correct approach.
Describe the wrong decision in one sentence of plain English, and ask ONE short question that
would make the student notice it themselves. No code, no formulas copied from the solution.

Return JSON: {"divergence_line":12,"wrong_decision":"...","question":"..."}""",
}
