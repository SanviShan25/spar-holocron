"""Setter mode (PS4, test effectiveness): how good is a test set at telling right from wrong?

For a demo problem, every candidate solution in its folder (buggy_*.cpp, wrong_*.cpp and ref.cpp)
is run against one shared pool of tests:
  llm    - Red Team's targeted inputs, asked once per wrong candidate (same prompt and cache as /redteam)
  edge   - gen.py at n=1 and n=2, plus any edge_*.txt
  stress - per wrong candidate, 200 random small tests shrunk to the smallest failure

The result is a tests x candidates kill matrix, the misconception each test targets, the first test
that kills each candidate with its smallest counterexample, the overall kill rate, and the wrong
candidates nothing killed (the coverage gap). ref.cpp should survive everything; if it doesn't,
that test disagrees with the brute force and is flagged rather than counted.

Results are cached in .cache/setter/ keyed by the candidate files, and always served from there
(unless refresh=True). With DEMO_MODE=1 a missing result is never computed (NotPrecomputed): the
matrix is too heavy for a free-tier server, so the demo ships them in backend/seed_cache/setter/.
"""
import hashlib
import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor

from . import llm, problems, redteam, runner, usercode
from .paths import CACHE
from .stress import WORKERS, CompileError, Judge, compile_user, stress

log = logging.getLogger("spar.setter")

SETTER_CACHE = CACHE / "setter"
MAX_SHOWN = 2_000  # chars of input/output kept per cell for display


def candidate_files(p: problems.Problem):
    wrong = sorted(p.dir.glob("buggy_*.cpp")) + sorted(p.dir.glob("wrong_*.cpp"))
    ref = p.file("ref.cpp")
    return wrong, ref


def run(problem_id: str, refresh: bool = False) -> dict:
    p = problems.load(problem_id)
    wrong_files, ref_file = candidate_files(p)
    files = wrong_files + [ref_file]
    codes = {f.stem: usercode.clean(f.read_text()) for f in files}

    cache_path = SETTER_CACHE / f"{p.id}-{_fingerprint(p, codes)}.json"
    if not refresh and cache_path.exists():
        try:
            return {**json.loads(cache_path.read_text()), "cached": True}
        except ValueError:
            pass

    if llm.demo_mode():
        raise llm.NotPrecomputed(
            "Precomputed results are available for the demo problems; run SPAR locally to build a new matrix."
        )

    judge = Judge(p.dir, p.time_limit_ms)
    warnings = []

    candidates = []
    for f in files:
        name = f.stem
        try:
            bin_ = compile_user(codes[name])
        except CompileError:
            warnings.append(f"{name}.cpp does not compile; left out of the matrix.")
            continue
        candidates.append({"name": name, "is_ref": f == ref_file, "bin": bin_})
    wrong = [c for c in candidates if not c["is_ref"]]

    pool, llm_failed = _build_pool(p, judge, codes, wrong)
    if llm_failed:
        warnings.append("Red Team (AI) is unavailable right now; the matrix uses edge and stress tests only.")

    # validate, dedupe, get the expected answer once per test
    with ThreadPoolExecutor(WORKERS) as ex:
        valid = list(ex.map(lambda t: judge.is_valid(t["input"]), pool))
    invalid_dropped = sum(1 for v in valid if not v)
    pool = _dedupe([t for t, ok in zip(pool, valid) if ok])
    with ThreadPoolExecutor(WORKERS) as ex:
        expected = list(ex.map(lambda t: judge.expected(t["input"]), pool))
    pool = [{**t, "expected": e} for t, e in zip(pool, expected) if e is not None]

    # the matrix: every test against every candidate
    jobs = [(i, c) for i in range(len(pool)) for c in candidates]
    with ThreadPoolExecutor(WORKERS) as ex:
        outcomes = list(ex.map(lambda j: _judge_one(judge, pool[j[0]], j[1]), jobs))
    cells = {(i, c["name"]): o for (i, c), o in zip(jobs, outcomes)}

    tests = []
    for i, t in enumerate(pool):
        row = {name: cells[(i, name)] for name in (c["name"] for c in candidates)}
        ref_broke = any(row[c["name"]]["killed"] for c in candidates if c["is_ref"])
        killed = [c["name"] for c in wrong if row[c["name"]]["killed"]]
        tests.append({
            "id": f"t{i + 1}",
            "source": t["source"],
            "targets": t["targets"],
            "category": t.get("category"),
            "found_on": t.get("found_on"),
            "input": _clip(t["input"]),
            "input_size": len(t["input"].split()),
            "expected": _clip(t["expected"].strip()),
            "results": {name: {"verdict": o["verdict"], "killed": o["killed"]} for name, o in row.items()},
            "kills": 0 if ref_broke else len(killed),
            "suspect": ref_broke,  # disagrees with ref: a bad test, not a kill
        })

    usable = [t for t in tests if not t["suspect"]]
    wrong_names = {c["name"] for c in wrong}
    kill_count = {n: sum(t["results"][n]["killed"] for t in usable) for n in wrong_names}
    for t in tests:
        # candidates only this test catches: drop it and the coverage gap grows
        t["unique_kills"] = [] if t["suspect"] else [n for n in _killed(t) if n in wrong_names and kill_count[n] == 1]

    per_candidate = []
    for c in candidates:
        name = c["name"]
        kills = [(i, t) for i, t in enumerate(tests) if not t["suspect"] and t["results"][name]["killed"]]
        entry = {"name": name, "is_ref": c["is_ref"], "killed": bool(kills), "killed_by": len(kills)}
        if kills:
            first_i, first = kills[0]
            # smallest killing input is the counterexample a setter (or student) wants to look at
            small_i, small = min(kills, key=lambda k: (len(pool[k[0]]["input"].split()), len(pool[k[0]]["input"])))
            cell = cells[(small_i, name)]
            entry["first_kill"] = {"test_id": first["id"], "source": first["source"], "targets": first["targets"]}
            entry["counterexample"] = {
                "test_id": small["id"],
                "input": _clip(pool[small_i]["input"]),
                "expected": _clip(pool[small_i]["expected"].strip()),
                "got": cell["got"],
                "verdict": cell["verdict"],
            }
        if c["is_ref"] and any(t["results"][name]["killed"] for t in tests):
            warnings.append("ref.cpp disagrees with the brute force on some tests; those rows are marked suspect.")
        per_candidate.append(entry)

    killed_wrong = [e for e in per_candidate if not e["is_ref"] and e["killed"]]
    result = {
        "problem_id": p.id,
        "title": p.title,
        "candidates": [{"name": c["name"], "is_ref": c["is_ref"]} for c in candidates],
        "tests": tests,
        "per_candidate": per_candidate,
        "kill_rate": round(len(killed_wrong) / len(wrong), 3) if wrong else None,
        "killed": len(killed_wrong),
        "wrong_total": len(wrong),
        "coverage_gap": [e["name"] for e in per_candidate if not e["is_ref"] and not e["killed"]],
        "summary": {
            "tests": len(tests),
            "by_source": {s: sum(t["source"] == s for t in tests) for s in ("llm", "edge", "stress")},
            "useless_tests": sum(1 for t in usable if t["kills"] == 0),
            "suspect_tests": len(tests) - len(usable),
            "invalid_dropped": invalid_dropped,
        },
        "warnings": list(dict.fromkeys(warnings)),
        "cached": False,
    }

    # never cache a degraded run: once the key works, DEMO_MODE must not keep serving the no-AI version
    if not llm_failed:
        SETTER_CACHE.mkdir(parents=True, exist_ok=True)
        tmp = cache_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(result, indent=1))
        os.replace(tmp, cache_path)
    return result


def _build_pool(p, judge, codes, wrong):
    pool, llm_failed = [], False

    def ask(c):
        try:
            return c["name"], redteam._ask_model(p, codes[c["name"]])
        except llm.LLMError as e:
            log.warning("setter: red team LLM failed for %s: %s", c["name"], e)
            return c["name"], None

    with ThreadPoolExecutor(4) as ex:
        answers = list(ex.map(ask, wrong))
    for name, ans in answers:
        if ans is None:
            llm_failed = True
            continue
        assumptions, tests = ans
        by_id = {a["id"]: a for a in assumptions}
        for t in tests:
            a = by_id.get(t["assumption_id"])
            pool.append({
                "input": t["input"], "source": "llm", "found_on": name,
                "targets": a["description"] if a else "Other suspicious input from the code review",
                "category": a["category"] if a else "other",
            })

    for t in redteam._edge_inputs(judge, p):
        pool.append({"input": t["input"], "source": "edge", "targets": t["targets"], "category": "boundary"})

    def shrunk(c):
        try:
            st = stress(p.dir, codes[c["name"]], n_tests=200, max_n=8, time_limit_ms=p.time_limit_ms)
            return c["name"], st["failure"]
        except Exception as e:  # one bad candidate shouldn't sink the matrix
            log.warning("setter: stress failed for %s: %s", c["name"], e)
            return c["name"], None

    with ThreadPoolExecutor(2) as ex:
        for name, f in ex.map(shrunk, wrong):
            if f:
                pool.append({"input": f["input"], "source": "stress", "found_on": name,
                             "targets": redteam.STRESS_TARGET, "category": "other"})
    return pool, llm_failed


def _judge_one(judge: Judge, t: dict, c: dict) -> dict:
    r = runner.run_binary(c["bin"], t["input"], judge.tl)
    if r.verdict == runner.OK:
        verdict = "OK" if runner.compare(r.stdout, t["expected"]) else "WA"
    else:
        verdict = r.verdict
    got = "" if r.verdict == runner.TLE else r.stdout.strip()
    return {"verdict": verdict, "killed": verdict != "OK", "got": _clip(got)}


def _killed(t: dict) -> list:
    return [n for n, r in t["results"].items() if r["killed"]]


def _fingerprint(p, codes: dict) -> str:
    h = hashlib.sha256(llm.model_name().encode())
    for name in sorted(codes):
        h.update(name.encode() + b"\0" + codes[name].encode())
    for extra in ("gen.py", "validator.py", "brute.cpp"):
        f = p.file(extra)
        if f.exists():
            h.update(f.read_bytes())
    for f in sorted(p.dir.glob("edge_*.txt")):
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def _dedupe(tests: list[dict]) -> list[dict]:
    seen, out = set(), []
    for t in tests:
        key = tuple(t["input"].split())
        if key not in seen:
            seen.add(key)
            out.append(t)
    return out


def _clip(s: str) -> str:
    return s if len(s) <= MAX_SHOWN else s[:MAX_SHOWN] + "\n..."
