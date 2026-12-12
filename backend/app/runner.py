"""Compile and run C++ / Python programs safely enough for a local demo.

- never shell=True, arguments always go in as a list
- every run has a wall-clock timeout and an output cap
- compiled binaries are cached by the SHA-256 of the source, so re-running the same ref.cpp
  a thousand times during a stress test costs one compile
"""
import hashlib
import os
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .paths import BIN_CACHE

CXX = os.environ.get("CXX", "g++")
CXXFLAGS = ["-std=c++17", "-O2", "-I", str(Path(__file__).parent / "cpp_include")]
if sys.platform == "darwin":
    # macOS gives the main thread an 8 MB stack; recursive DFS on 2e5 nodes needs more
    CXXFLAGS += ["-Wl,-stack_size,0x10000000"]

COMPILE_TIMEOUT_S = 30
OUTPUT_CAP = 1 << 20  # 1 MB
MAX_COMPILE_MSG = 2000

# Verdicts, as in the API contract
OK, TLE, RE, CE = "OK", "TLE", "RE", "CE"


@dataclass
class Compiled:
    ok: bool
    binary: Path | None = None
    error: str = ""


@dataclass
class RunResult:
    verdict: str
    stdout: str
    stderr: str = ""
    time_ms: int = 0
    exit_code: int | None = None
    truncated: bool = False

    def to_api(self) -> dict:
        return {"stdout": self.stdout, "time_ms": self.time_ms, "verdict": self.verdict}


_compile_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def _lock_for(key: str) -> threading.Lock:
    with _locks_guard:
        return _compile_locks.setdefault(key, threading.Lock())


def compile_cpp(source: str) -> Compiled:
    key = hashlib.sha256((source + "\0" + " ".join(CXXFLAGS)).encode()).hexdigest()
    BIN_CACHE.mkdir(parents=True, exist_ok=True)
    binary = BIN_CACHE / key
    # A failed compile is cached too, so hammering /run with broken code doesn't re-invoke g++
    err_file = BIN_CACHE / f"{key}.err"

    with _lock_for(key):
        if binary.exists():
            return Compiled(True, binary)
        if err_file.exists():
            return Compiled(False, error=err_file.read_text())

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "main.cpp"
            src.write_text(source)
            out = Path(tmp) / "main"
            try:
                proc = subprocess.run(
                    [CXX, *CXXFLAGS, str(src), "-o", str(out)],
                    capture_output=True,
                    text=True,
                    timeout=COMPILE_TIMEOUT_S,
                )
            except subprocess.TimeoutExpired:
                return Compiled(False, error="compilation timed out")

            if proc.returncode != 0:
                msg = _trim_compiler_output(proc.stderr, tmp)
                err_file.write_text(msg)
                return Compiled(False, error=msg)

            # move into place atomically so a concurrent reader never sees half a binary
            os.replace(out, binary)
            _prime(binary)
    return Compiled(True, binary)


def _prime(binary: Path):
    """macOS scans every new executable on its first exec (~300 ms here). Pay that now, with empty
    stdin, so it doesn't get counted against the time limit of a real test and look like a TLE."""
    if sys.platform != "darwin":
        return
    try:
        subprocess.run([str(binary)], stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
    except (subprocess.TimeoutExpired, OSError):
        pass


def _trim_compiler_output(stderr: str, tmpdir: str) -> str:
    # temp paths are noise to the user; "main.cpp:7:5: error: ..." reads better
    text = stderr.replace(tmpdir + "/", "")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    # first error + its context is what matters; a template error can be 400 lines long
    out = "\n".join(lines[:25])
    if len(out) > MAX_COMPILE_MSG:
        out = out[:MAX_COMPILE_MSG].rstrip() + "\n..."
    elif len(lines) > 25:
        out += f"\n... ({len(lines) - 25} more lines)"
    return out


def run_binary(binary: Path, stdin: str = "", timeout_s: float = 2.0, output_cap: int = OUTPUT_CAP) -> RunResult:
    return _run([str(binary)], stdin, timeout_s, output_cap)


def run_python(path: Path | str, args: list = (), stdin: str = "", timeout_s: float = 10.0) -> RunResult:
    """For gen.py / validator.py. Uses the same interpreter as the server."""
    cmd = [sys.executable, str(path), *map(str, args)]
    return _run(cmd, stdin, timeout_s, OUTPUT_CAP * 16, cwd=Path(path).parent)


def run_cpp(source: str, stdin: str = "", timeout_s: float = 2.0) -> RunResult:
    """Compile + run in one go. Used by POST /run."""
    c = compile_cpp(source)
    if not c.ok:
        return RunResult(CE, "", stderr=c.error)
    return run_binary(c.binary, stdin, timeout_s)


def _run(cmd: list, stdin: str, timeout_s: float, cap: int, cwd: Path | None = None) -> RunResult:
    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=cwd,
        )
    except OSError as e:
        return RunResult(RE, "", stderr=str(e))

    out, err = bytearray(), bytearray()
    overflow = threading.Event()

    # Read in threads so a program that floods stdout can't fill RAM: we stop at the cap and kill it.
    def pump(stream, buf, limit):
        while chunk := stream.read(65536):
            room = limit - len(buf)
            if len(chunk) > room:
                buf += chunk[:room]
                overflow.set()
                proc.kill()
                break
            buf += chunk

    def feed():
        try:
            proc.stdin.write(stdin.encode())
        except (BrokenPipeError, OSError):
            pass  # program exited without reading everything; that's allowed
        finally:
            try:
                proc.stdin.close()
            except OSError:
                pass

    threads = [
        threading.Thread(target=pump, args=(proc.stdout, out, cap), daemon=True),
        threading.Thread(target=pump, args=(proc.stderr, err, 64 * 1024), daemon=True),
        threading.Thread(target=feed, daemon=True),
    ]
    start = time.perf_counter()
    for t in threads:
        t.start()

    timed_out = False
    try:
        proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        proc.kill()
        proc.wait()
    elapsed = int((time.perf_counter() - start) * 1000)
    for t in threads:
        t.join(timeout=1)

    stdout = out.decode(errors="replace")
    stderr = err.decode(errors="replace")

    if timed_out:
        return RunResult(TLE, stdout, stderr, elapsed, None)
    if overflow.is_set():
        return RunResult(RE, stdout, "output limit exceeded", elapsed, proc.returncode, truncated=True)
    if proc.returncode != 0:
        return RunResult(RE, stdout, stderr or _describe_exit(proc.returncode), elapsed, proc.returncode)
    return RunResult(OK, stdout, stderr, elapsed, 0)


def _describe_exit(code: int) -> str:
    if code < 0:
        import signal

        try:
            return f"killed by {signal.Signals(-code).name}"
        except ValueError:
            pass
    return f"exit code {code}"


def compare(a: str, b: str) -> bool:
    """Token-wise comparison, like most CF checkers: whitespace and trailing newlines don't matter."""
    return a.split() == b.split()
