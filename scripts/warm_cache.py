"""Fill backend/.cache/llm before the demo so DEMO_MODE=1 never has to touch the network.

For every demo problem and each of its buggy_*/wrong_* files this runs Red Team and Divergence
(with and without the failing input, since the frontend may send either), the Setter mode kill
matrix (PS4), and the Mutator once per micro-skill of the problem.

    backend/.venv/bin/python scripts/warm_cache.py                 # everything, reuse cache
    backend/.venv/bin/python scripts/warm_cache.py --only twosum   # one problem
    backend/.venv/bin/python scripts/warm_cache.py --refresh       # ignore cache, ask the model again
    backend/.venv/bin/python scripts/warm_cache.py --no-mutate     # skip the slow part

It also warms the growth prompts (bug genome classification of every buggy file, a note draft for
every ref solution, and the seeded spar_demo quiz) and the Codeforces problemset cache.
"""
import argparse
import logging
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from dotenv import load_dotenv  # noqa: E402

from app.paths import BACKEND  # noqa: E402

load_dotenv(BACKEND / ".env")

from app import divergence, mutate, problems, redteam, setter, usercode  # noqa: E402
from app.growth import genome, notes, quiz, store  # noqa: E402
from app.twin import cf_client  # noqa: E402

WARM_HANDLE = "_warmcache"  # throwaway user so note drafts don't land in anyone's notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="problem ids to warm (default: all)")
    ap.add_argument("--refresh", action="store_true", help="call the model even if cached")
    ap.add_argument("--no-mutate", action="store_true")
    ap.add_argument("--skill", action="append", default=[], help="extra weak_skill to warm the Mutator for")
    args = ap.parse_args()
    logging.basicConfig(level=logging.ERROR)  # keep the table readable

    # DEMO_MODE=1 means "use the cache when it's there", which is exactly what a re-run wants
    os.environ["DEMO_MODE"] = "0" if args.refresh else "1"

    todo = [p for p in problems.list_all() if not args.only or p.id in args.only]
    if not todo:
        sys.exit("no matching problems in demo/problems")

    failures = 0
    for p in todo:
        attempts = sorted(p.dir.glob("buggy_*.cpp")) + sorted(p.dir.glob("wrong_*.cpp"))
        print(f"\n== {p.id}: {p.title} ({len(attempts)} attempts)")

        for f in attempts:
            code = usercode.clean(f.read_text())
            rt = step(f"redteam    {f.stem}", lambda: redteam.run(p.id, code),
                      lambda r: f"{r['summary']['broken']}/{r['summary']['total']} broke, "
                                f"{len(r['assumptions'])} assumptions")
            if rt is None:
                failures += 1
                continue
            if rt["summary"]["broken"] == 0:
                print(f"   ! {f.stem} survived every test; is it actually buggy?")

            fail_in = divergence.pick_failing_input(rt)
            for label, inp in (("w/ input", fail_in), ("no input", None)):
                ok = step(f"divergence {f.stem} {label}", lambda: divergence.run(p.id, code, inp),
                          lambda r: f"line {r['divergence_line']}: {r['question'][:60]}")
                failures += ok is None

        # PS4 setter mode reuses the red team answers above, so this is mostly local compute
        if attempts:
            r = step("setter     kill matrix", lambda: setter.run(p.id, refresh=args.refresh),
                     lambda r: f"kill {r['killed']}/{r['wrong_total']}, {r['summary']['tests']} tests, "
                               f"gap {r['coverage_gap'] or 'none'}" + (" (NOT cached: AI down)" if r["warnings"] and
                               any("unavailable" in w for w in r["warnings"]) else ""))
            failures += r is None

        ref = p.file("ref.cpp").read_text()
        for f in attempts:
            failures += step(f"genome     {f.stem}", lambda: genome.classify(f.read_text(), ref),
                             lambda r: f"{r['category']}: {r['description'][:50]}") is None
        failures += step("note draft ref.cpp", lambda: notes.draft(WARM_HANDLE, p.id, ref, None),
                         lambda r: r["title"][:60]) is None

        if args.no_mutate:
            continue
        for skill in dict.fromkeys(p.micro_skills + args.skill):
            r = step(f"mutate     {skill}", lambda: mutate.run(p.id, skill),
                     lambda r: f"{r['status']} {r['verified']['passed']}/{r['verified']['tests_run']} -> {r['variant_id']}")
            failures += r is None or r["status"] != "verified"

    print("\n== growth / twin")
    step("quiz for spar_demo", lambda: quiz.make(store.load("spar_demo")), lambda r: f"{r['source']}, {len(r['questions'])} questions")
    step("codeforces problemset", cf_client.catalog, lambda r: f"{len(r)} problems")
    (store.USERS / f"{WARM_HANDLE}.json").unlink(missing_ok=True)

    print(f"\ndone, {failures} problem(s)" if failures else "\ndone, all good")
    sys.exit(1 if failures else 0)


def step(label, fn, describe):
    t = time.time()
    print(f"   {label:<42}", end=" ", flush=True)
    try:
        r = fn()
    except Exception as e:
        print(f"FAILED  {type(e).__name__}: {str(e)[:150]}")
        return None
    print(f"{time.time() - t:5.1f}s  {describe(r)}")
    return r


if __name__ == "__main__":
    main()
