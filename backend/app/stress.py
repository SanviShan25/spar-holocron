"""Generator-driven stress testing: gen -> validator -> brute vs user, then shrink the failure.

The Judge class wraps one problem folder (compiled brute/ref + gen/validator) so Red Team and
the Mutator can reuse the same plumbing instead of each re-implementing "run this input".
"""
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

from . import runner

WORKERS = min(8, os.cpu_count() or 4)
# brute gets this long before we give up on it and ask ref instead (it's O(n!) half the time)
BRUTE_TIMEOUT_S = 1.5


class SetupError(Exception):
    """The problem folder itself is broken (ref doesn't compile, gen crashes, ...)."""


class CompileError(Exception):
    """The student's code doesn't compile. Carries the trimmed compiler message."""


@dataclass
class Case:
    input: str
    expected: str
    got: str
    verdict: str  # OK | WA | TLE | RE
    broke: bool
    seed: int | None = None
    max_n: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class Judge:
    def __init__(self, problem_dir: Path, time_limit_ms: int = 2000):
        self.dir = Path(problem_dir)
        self.tl = time_limit_ms / 1000
        self.ref = self._compile("ref.cpp")
        self.brute = self._compile("brute.cpp", required=False)
        self.gen_py = self.dir / "gen.py"
        self.validator_py = self.dir / "validator.py"

    def _compile(self, name: str, required: bool = True):
        path = self.dir / name
        if not path.exists():
            if required:
                raise SetupError(f"{name} is missing")
            return None
        c = runner.compile_cpp(path.read_text())
        if not c.ok:
            raise SetupError(f"{name} does not compile:\n{c.error}")
        return c.binary

    # inputs

    def generate(self, seed: int, max_n: int) -> str:
        r = runner.run_python(self.gen_py, [seed, max_n], timeout_s=10)
        if r.verdict != runner.OK:
            raise SetupError(f"gen.py failed (seed={seed}, max_n={max_n}): {r.stderr.strip()[-300:]}")
        return r.stdout

    def is_valid(self, inp: str) -> bool:
        if not self.validator_py.exists():
            return True
        return runner.run_python(self.validator_py, stdin=inp, timeout_s=10).verdict == runner.OK

    # answers

    def expected(self, inp: str) -> str | None:
        """Brute if it finishes quickly, otherwise ref. None if neither could answer."""
        if self.brute:
            r = runner.run_binary(self.brute, inp, BRUTE_TIMEOUT_S)
            if r.verdict == runner.OK:
                return r.stdout
        r = runner.run_binary(self.ref, inp, max(self.tl * 2, 2))
        return r.stdout if r.verdict == runner.OK else None

    def check(self, user_bin: Path, inp: str, seed=None, max_n=None) -> Case | None:
        exp = self.expected(inp)
        if exp is None:
            return None  # our side couldn't solve it, so we can't judge it either
        r = runner.run_binary(user_bin, inp, self.tl)
        if r.verdict == runner.OK:
            verdict = "OK" if runner.compare(r.stdout, exp) else "WA"
        else:
            verdict = r.verdict
        return Case(
            input=inp,
            expected=exp.strip(),
            got=(r.stdout.strip() if r.verdict != runner.TLE else "")[:2000],
            verdict=verdict,
            broke=verdict != "OK",
            seed=seed,
            max_n=max_n,
        )

    def try_seed(self, user_bin: Path, seed: int, max_n: int) -> Case | None:
        inp = self.generate(seed, max_n)
        if not self.is_valid(inp):
            # a generator producing invalid input is a bug in the problem, not the student's code
            return None
        return self.check(user_bin, inp, seed, max_n)


def compile_user(code: str) -> Path:
    c = runner.compile_cpp(code)
    if not c.ok:
        raise CompileError(c.error)
    return c.binary


def _first_failure(judge: Judge, user_bin: Path, seeds: list[int], max_n: int) -> Case | None:
    """Run seeds in parallel, return the failing case with the smallest seed (deterministic)."""
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda s: judge.try_seed(user_bin, s, max_n), seeds))
    for c in results:
        if c and c.broke:
            return c
    return None


def stress(problem_dir: Path, user_code: str, n_tests: int = 200, max_n: int = 10,
           time_limit_ms: int = 2000, shrink_seeds: int = 60) -> dict:
    judge = Judge(problem_dir, time_limit_ms)
    user_bin = compile_user(user_code)

    # batches keep us from running all n_tests when the code breaks on test 3
    found = None
    batch = WORKERS * 4
    tests_run = 0
    for start in range(1, n_tests + 1, batch):
        seeds = list(range(start, min(start + batch, n_tests + 1)))
        tests_run += len(seeds)
        found = _first_failure(judge, user_bin, seeds, max_n)
        if found:
            break

    if not found:
        return {"tests_run": tests_run, "failure": None}

    smallest = shrink(judge, user_bin, found, shrink_seeds)
    return {"tests_run": tests_run, "failure": smallest.to_dict(), "original_max_n": found.max_n}


def shrink(judge: Judge, user_bin: Path, case: Case, seeds_per_level: int = 120) -> Case:
    """Halve max_n and look for a failure at each size; keep the shortest failing input.

    This isn't real delta-debugging, but with a decent generator it usually lands on something
    like n=2 within a second or two, which is what a student actually wants to stare at.
    Random generators hit small failures rarely, so one empty level isn't proof that smaller
    sizes can't fail; we give up after two empty levels in a row.
    """
    best = case
    m = (case.max_n or 1) // 2
    level, misses = 1, 0
    while m >= 1 and misses < 2:
        # fresh seed range per level so we're not re-testing the same inputs
        seeds = list(range(level * 100_000, level * 100_000 + seeds_per_level))
        c = _first_failure(judge, user_bin, seeds, m)
        if c is None:
            misses += 1
        else:
            misses = 0
            if _size(c.input) < _size(best.input):
                best = c
        m //= 2
        level += 1
    return best


def _size(inp: str) -> tuple:
    return (len(inp.split()), len(inp))
