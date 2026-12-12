"""Mutator: generate a new problem aimed at the user's weakest micro-skill, and only accept it
if ref and brute agree on ~1000 random small inputs (differential verification).

The model writes four programs at once and gets one of them subtly wrong surprisingly often,
so a variant earns "verified" only by surviving the checks below. One repair round is allowed.
"""
import hashlib
import json
import logging
import os
import re
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import llm, problems, runner
from .paths import CACHE, DATA, GENERATED
from .stress import WORKERS, Judge, SetupError

log = logging.getLogger("spar.mutate")

REQUIRED = ("title", "statement", "skill_targeted", "ref_cpp", "brute_cpp", "gen_py", "validator_py")
VERIFY_MAX_N = 6
BIG_N = 200_000
SPEED_BUDGET_S = 4.0  # total wall time for the max-size timing step (free-tier CPUs are slow)
REJECTED = CACHE / "rejected"


class VerifyFailed(Exception):
    pass


def default_tests() -> int:
    try:
        return max(50, int(os.environ.get("MUTATE_TESTS", "1000")))
    except ValueError:
        return 1000


def run(problem_id: str, weak_skill: str, n_tests: int | None = None, on_progress=None) -> dict:
    base = problems.load(problem_id)
    n_tests = n_tests or default_tests()

    # a variant for this (base problem, skill) that already passed verification is the answer
    existing = _existing_variant(problem_id, weak_skill)
    if existing:
        return existing
    if llm.demo_mode():
        raise llm.NotPrecomputed(
            "Precomputed variants are available for the demo tour's problem and skill; "
            "run SPAR locally to generate a new one."
        )

    variables = {
        "base_statement": base.statement,
        "base_skills": ", ".join(base.micro_skills) or "unknown",
        "weak_skill": weak_skill,
        "weak_skill_description": skill_description(weak_skill),
    }

    spec = llm.call_json("mutator", variables, required=REQUIRED)
    variant_id = _variant_id(problem_id, weak_skill, spec)

    # Same LLM answer -> same id. In DEMO_MODE this skips the whole verification on a re-run.
    done = _already_verified(variant_id)
    if done:
        return done

    attempt_dir = _write(variant_id, spec, base, weak_skill)
    try:
        report = verify(attempt_dir, n_tests, on_progress)
    except VerifyFailed as first_error:
        log.info("variant %s failed verification, asking for a repair: %s", variant_id, first_error)
        try:
            spec = llm.call_json("mutator", variables, required=REQUIRED,
                                 extra=_repair_note(spec, str(first_error)))
            _write(variant_id, spec, base, weak_skill)
            report = verify(attempt_dir, n_tests, on_progress)
        except (VerifyFailed, llm.LLMError) as e:
            return _reject(variant_id, spec, weak_skill, attempt_dir, str(e))

    meta = json.loads((attempt_dir / "meta.json").read_text())
    meta.update(status="verified", verified=report)
    (attempt_dir / "meta.json").write_text(json.dumps(meta, indent=2))
    return _response(variant_id, spec, weak_skill, report, "verified")


def verify(problem_dir: Path, n_tests: int = 1000, on_progress=None) -> dict:
    try:
        judge = Judge(problem_dir)
    except SetupError as e:
        raise VerifyFailed(str(e))
    if judge.brute is None:
        raise VerifyFailed("brute.cpp is missing")

    tests_run = passed = 0
    seen_inputs = set()
    batch = WORKERS * 8

    def one(seed):
        try:
            inp = judge.generate(seed, VERIFY_MAX_N)
        except SetupError as e:
            return "error", str(e), ""
        if not judge.is_valid(inp):
            return "invalid", "", inp
        a = runner.run_binary(judge.ref, inp, 2)
        b = runner.run_binary(judge.brute, inp, 5)
        if a.verdict != runner.OK:
            return "fail", f"ref.cpp gave {a.verdict} {a.stderr.strip()[:200]}", inp
        if b.verdict != runner.OK:
            return "fail", f"brute.cpp gave {b.verdict} {b.stderr.strip()[:200]}", inp
        if not runner.compare(a.stdout, b.stdout):
            return "fail", f"ref printed {_clip(a.stdout)} but brute printed {_clip(b.stdout)}", inp
        return "ok", "", inp

    with ThreadPoolExecutor(WORKERS) as pool:
        for start in range(1, n_tests + 1, batch):
            seeds = range(start, min(start + batch, n_tests + 1))
            for status, msg, inp in pool.map(one, seeds):
                tests_run += 1
                if status == "error":
                    raise VerifyFailed(msg)
                if status == "invalid":
                    raise VerifyFailed(f"gen.py produced input that validator.py rejects:\n{_clip(inp, 300)}")
                if status == "fail":
                    raise VerifyFailed(f"mismatch on input:\n{_clip(inp, 300)}\n{msg}")
                passed += 1
                seen_inputs.add(inp)
            if on_progress:
                on_progress(tests_run, n_tests)

    # A generator that prints the same three inputs a thousand times proves nothing.
    if len(seen_inputs) < min(30, n_tests // 4):
        raise VerifyFailed(f"gen.py is barely random: only {len(seen_inputs)} distinct inputs in {n_tests} seeds")

    _check_speed(judge)
    return {"tests_run": tests_run, "passed": passed, "distinct_inputs": len(seen_inputs)}


def _check_speed(judge: Judge):
    """ref must handle max-size input within the time limit, otherwise it's not a real solution.

    Up to 3 max-size seeds, but stop once SPEED_BUDGET_S is spent (always at least one).
    """
    start = time.monotonic()
    for seed in (1, 2, 3):
        if seed > 1 and time.monotonic() - start > SPEED_BUDGET_S:
            break
        inp = judge.generate(seed, BIG_N)
        if not judge.is_valid(inp):
            raise VerifyFailed(f"gen.py with max_n={BIG_N} breaks the constraints; it must clamp to them")
        r = runner.run_binary(judge.ref, inp, judge.tl)
        if r.verdict != runner.OK:
            raise VerifyFailed(f"ref.cpp gave {r.verdict} on a max-size test ({r.time_ms} ms)")


def skill_description(skill_id: str) -> str:
    """Look the skill up in data/taxonomy.json; tolerate whatever shape C ends up using."""
    path = DATA / "taxonomy.json"
    try:
        tax = json.loads(path.read_text())
    except (OSError, ValueError):
        tax = None

    items = []
    if isinstance(tax, dict):
        if skill_id in tax:
            v = tax[skill_id]
            return v if isinstance(v, str) else (v.get("description") or v.get("name") or skill_id)
        for v in tax.values():
            if isinstance(v, list):
                items += v
    elif isinstance(tax, list):
        items = tax

    def walk(nodes):
        for n in nodes:
            if not isinstance(n, dict):
                continue
            if n.get("id") == skill_id:
                return n.get("description") or n.get("name")
            found = walk(n.get("skills") or n.get("children") or [])
            if found:
                return found
        return None

    return walk(items) or skill_id.removeprefix("sk_").replace("_", " ")


def _variant_id(problem_id: str, skill: str, spec: dict) -> str:
    h = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:6]
    short = re.sub(r"[^a-z0-9]+", "_", skill.lower().removeprefix("sk_")).strip("_")[:24]
    return f"{problem_id}_{short}_{h}"


def _write(variant_id: str, spec: dict, base: problems.Problem, skill: str) -> Path:
    d = GENERATED / variant_id
    d.mkdir(parents=True, exist_ok=True)

    statement = str(spec["statement"]).strip()
    constraints = str(spec.get("constraints") or "").strip()
    if constraints and not re.search(r"^#+\s*constraints?", statement, re.I | re.M):
        statement += f"\n\n## Constraints\n{constraints}"

    (d / "statement.md").write_text(f"# {spec['title']}\n\n{statement}\n")
    (d / "ref.cpp").write_text(_code(spec["ref_cpp"]))
    (d / "brute.cpp").write_text(_code(spec["brute_cpp"]))
    (d / "gen.py").write_text(_code(spec["gen_py"]))
    (d / "validator.py").write_text(_code(spec["validator_py"]))
    meta = {
        "id": variant_id,
        "title": spec["title"],
        "rating": base.rating,
        "micro_skills": [skill],
        "time_limit_ms": 2000,
        "base_problem": base.id,
        "status": "pending",
    }
    (d / "meta.json").write_text(json.dumps(meta, indent=2))
    return d


def _code(s) -> str:
    # strip a ```cpp fence if the model wrapped the code in one
    s = str(s).strip()
    m = re.match(r"^```[\w+]*\n(.*?)\n?```$", s, re.S)
    return (m.group(1) if m else s) + "\n"


def _existing_variant(problem_id: str, skill: str) -> dict | None:
    """Newest verified variant in demo/generated/ for this (base problem, skill), if any."""
    if not GENERATED.is_dir():
        return None
    found = []
    for meta_path in GENERATED.glob("*/meta.json"):
        try:
            meta = json.loads(meta_path.read_text())
        except (OSError, ValueError):
            continue
        if (meta.get("status") == "verified" and meta.get("base_problem") == problem_id
                and skill in (meta.get("micro_skills") or [])):
            found.append((meta_path.stat().st_mtime, meta_path.parent.name))
    for _, variant_id in sorted(found, reverse=True):
        try:
            return _already_verified(variant_id)
        except Exception as e:  # a broken folder shouldn't block generating a fresh one
            log.warning("skipping stored variant %s: %s", variant_id, e)
    return None


def _already_verified(variant_id: str) -> dict | None:
    meta_path = GENERATED / variant_id / "meta.json"
    if not meta_path.exists():
        return None
    meta = json.loads(meta_path.read_text())
    if meta.get("status") != "verified":
        return None
    p = problems.load(variant_id)
    spec = {"title": meta["title"], "statement": p.statement}
    return _response(variant_id, spec, meta["micro_skills"][0], meta["verified"], "verified")


def _reject(variant_id, spec, skill, d: Path, reason: str) -> dict:
    # keep the evidence around for debugging, but out of demo/generated
    REJECTED.mkdir(parents=True, exist_ok=True)
    dest = REJECTED / variant_id
    shutil.rmtree(dest, ignore_errors=True)
    shutil.move(str(d), dest)
    (dest / "reason.txt").write_text(reason)
    out = _response(variant_id, spec, skill, {"tests_run": 0, "passed": 0}, "rejected")
    out["reason"] = reason[:500]
    return out


def _response(variant_id, spec, skill, report, status) -> dict:
    statement = spec.get("statement", "")
    if not statement.lstrip().startswith("#"):
        statement = f"# {spec.get('title', '')}\n\n{statement}"
    return {
        "variant_id": variant_id,
        "title": spec.get("title", ""),
        "statement": statement,
        "skill_targeted": skill,
        "verified": {"tests_run": report.get("tests_run", 0), "passed": report.get("passed", 0)},
        "status": status,
    }


def _repair_note(spec: dict, error: str) -> str:
    prev = {k: spec.get(k) for k in REQUIRED}
    return (
        "Your previous answer FAILED automatic verification (ref vs brute on random small inputs).\n"
        f"Error:\n{error[:1500]}\n\n"
        f"Previous answer:\n{json.dumps(prev)[:12000]}\n\n"
        "Find the bug (it may be in ref, brute, gen or validator), fix it, and return the complete "
        "corrected JSON object with all fields."
    )


def _clip(s: str, n: int = 80) -> str:
    s = s.strip()
    return s if len(s) <= n else s[:n] + "..."
