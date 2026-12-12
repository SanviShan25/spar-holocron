"""HTTP endpoints for the engine (runner, Red Team, Mutator, Divergence)."""
from contextlib import contextmanager

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from . import divergence, llm, mutate, problems, redteam, runner, setter, usercode
from .stress import CompileError, SetupError

router = APIRouter()

MAX_CODE = 100_000
MAX_INPUT = 5_000_000


class RunReq(BaseModel):
    code: str = Field(max_length=MAX_CODE)
    input: str = Field("", max_length=MAX_INPUT)
    time_limit_ms: int = Field(2000, ge=100, le=10_000)


class RedTeamReq(BaseModel):
    problem_id: str
    code: str = Field(min_length=1, max_length=MAX_CODE)


@router.post("/run")
def run(req: RunReq):
    r = runner.run_cpp(req.code, req.input, req.time_limit_ms / 1000)
    body = r.to_api()
    # not in the original contract, but the editor needs the compiler message to be useful
    if r.verdict in (runner.CE, runner.RE) and r.stderr:
        body["error"] = r.stderr[-2000:]
    return body


@router.post("/redteam")
def run_redteam(req: RedTeamReq):
    with _engine_errors():
        return redteam.run(req.problem_id, req.code)


class SetterReq(BaseModel):
    problem_id: str
    refresh: bool = False


@router.post("/redteam/setter")
def run_setter(req: SetterReq):
    """PS4 test effectiveness: Red Team + stress tests against every candidate in the problem folder."""
    with _engine_errors():
        return setter.run(req.problem_id, req.refresh)


class MutateReq(BaseModel):
    problem_id: str
    weak_skill: str = Field(min_length=1, max_length=100)
    n_tests: int | None = Field(None, ge=50, le=5000)  # default: env MUTATE_TESTS (1000)


@router.post("/mutate")
def run_mutate(req: MutateReq):
    with _engine_errors():
        return mutate.run(req.problem_id, req.weak_skill, req.n_tests)


class DivergenceReq(BaseModel):
    problem_id: str
    wrong_code: str = Field(min_length=1, max_length=MAX_CODE)
    # optional: the frontend can pass the input Red Team already found, saves a stress run
    failing_input: str | None = Field(None, max_length=MAX_INPUT)


@router.post("/divergence")
def run_divergence(req: DivergenceReq):
    with _engine_errors():
        return divergence.run(req.problem_id, req.wrong_code, req.failing_input)


@router.get("/problems/{problem_id}/attempts")
def demo_attempts(problem_id: str):
    """The buggy_*/wrong_* files of a demo problem, with the BUG answer-key comment removed."""
    p = problems.load(problem_id)
    files = sorted(p.dir.glob("buggy_*.cpp")) + sorted(p.dir.glob("wrong_*.cpp"))
    return [{"name": f.stem, "code": usercode.clean(f.read_text())} for f in files]


@contextmanager
def _engine_errors():
    """Turns engine exceptions into short JSON errors instead of 500s with a traceback."""
    try:
        yield
    except llm.NotPrecomputed as e:
        raise HTTPException(409, str(e))
    except CompileError as e:
        raise HTTPException(422, f"Your code does not compile:\n{e}")
    except SetupError as e:
        raise HTTPException(500, f"Problem setup is broken: {e}")
    except llm.LLMError as e:
        raise HTTPException(503, f"AI service unavailable: {e}")
