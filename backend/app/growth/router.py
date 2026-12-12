"""Growth features: notes, Bug Genome, quizzes, revision, weekly report, company insights."""
import json

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .. import problems
from ..paths import DATA
from . import genome, notes, quiz, revise, store

router = APIRouter()

MAX_CODE = 100_000


def _user(handle: str) -> dict:
    try:
        return store.load(handle)
    except store.BadHandle:
        raise HTTPException(400, "invalid handle")


def _edit(handle: str):
    # store.edit only touches the path once the with-block starts, so check the handle here
    try:
        store._path(handle)
    except store.BadHandle:
        raise HTTPException(400, "invalid handle")
    return store.edit(handle)


# ---- notes ---------------------------------------------------------------------------------

class NoteDraftReq(BaseModel):
    handle: str
    problem_id: str
    code: str = Field(min_length=1, max_length=MAX_CODE)
    redteam: dict | None = None


@router.post("/notes/draft")
def notes_draft(req: NoteDraftReq):
    _user(req.handle)
    return notes.draft(req.handle, req.problem_id, req.code, req.redteam)


class NoteUpdate(BaseModel):
    handle: str
    title: str | None = Field(None, max_length=200)
    key_observation: str | None = Field(None, max_length=2000)
    mistake_fixed: str | None = Field(None, max_length=2000)
    complexity: str | None = Field(None, max_length=200)
    skills: list[str] | None = None
    revise_question: str | None = Field(None, max_length=1000)


@router.put("/notes/{note_id}")
def notes_update(note_id: str, req: NoteUpdate):
    _user(req.handle)
    try:
        return notes.update(req.handle, note_id, req.model_dump(exclude={"handle"}))
    except KeyError:
        raise HTTPException(404, "no such note")


@router.get("/notes/{handle}")
def notes_list(handle: str, skill: str | None = None, q: str | None = None):
    _user(handle)
    return notes.search(handle, skill, q)


# ---- bug genome ----------------------------------------------------------------------------

class GenomeRecordReq(BaseModel):
    handle: str
    problem_id: str
    wrong_code: str = Field(min_length=1, max_length=MAX_CODE)
    ac_code: str = Field(min_length=1, max_length=MAX_CODE)


@router.post("/genome/record")
def genome_record(req: GenomeRecordReq):
    try:
        title = problems.load(req.problem_id).title
    except problems.ProblemNotFound:
        title = req.problem_id  # a CF problem solved elsewhere is fine too
    with _edit(req.handle) as d:
        res = genome.record(d, req.problem_id, req.wrong_code, req.ac_code)
        revise.add_resolve(d, req.problem_id, title)
    return res


@router.get("/genome/{handle}")
def genome_get(handle: str):
    return genome.summary(_user(handle))


class PrecheckReq(BaseModel):
    handle: str
    code: str = Field(min_length=1, max_length=MAX_CODE)


@router.post("/genome/precheck")
def genome_precheck(req: PrecheckReq):
    return genome.precheck(_user(req.handle), req.code)


# ---- quiz ----------------------------------------------------------------------------------

@router.get("/quiz/{handle}")
def quiz_get(handle: str, n: int = Query(5, ge=1, le=10)):
    return quiz.make(_user(handle), n)


class QuizAnswer(BaseModel):
    question: dict
    correct: bool


@router.post("/quiz/{handle}/answer")
def quiz_answer(handle: str, req: QuizAnswer):
    with _edit(handle) as d:
        quiz.answer(d, req.question, req.correct)
    return {"ok": True}


# ---- revision & report ---------------------------------------------------------------------

@router.get("/revise/{handle}/today")
def revise_today(handle: str):
    return revise.today(_user(handle))


class ReviewReq(BaseModel):
    item_id: str
    grade: int = Field(ge=0, le=5)


@router.post("/revise/{handle}/review")
def revise_review(handle: str, req: ReviewReq):
    with _edit(handle) as d:
        try:
            return revise.review(d, req.item_id, req.grade)
        except KeyError:
            raise HTTPException(404, "no such revision item")


@router.get("/report/{handle}/weekly")
def report_weekly(handle: str):
    data = _user(handle)
    weakest = None
    try:  # the Twin is a nice-to-have here; the report works without Codeforces
        from ..twin import cf_client, model
        attempts, _ = cf_client.attempts(handle)
        weakest = model.build(attempts, cf_client.catalog()).weakest(3)
    except Exception:
        pass
    return revise.weekly(handle, data, weakest)


# ---- company -------------------------------------------------------------------------------

@router.get("/company/insights")
def company_insights():
    return json.loads((DATA / "seed_company.json").read_text())
