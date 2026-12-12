import re

from fastapi import APIRouter, HTTPException

from .. import problems
from . import cf_client, model

router = APIRouter(prefix="/twin")

_HANDLE = re.compile(r"^[A-Za-z0-9_.\-]{1,24}$")


def _load(handle: str):
    if not _HANDLE.match(handle):
        raise HTTPException(400, "that doesn't look like a Codeforces handle")
    try:
        attempts, source = cf_client.attempts(handle)
    except cf_client.UnknownHandle:
        raise HTTPException(404, f"Codeforces has no user '{handle}'")
    except cf_client.CFUnavailable:
        raise HTTPException(503, "Codeforces is unreachable and this handle isn't cached. "
                                 "Try spar_demo or meera_k.")
    catalog = cf_client.catalog()
    return attempts, source, catalog, model.build(attempts, catalog)


@router.get("/skills")
def skill_list():
    return [{k: s[k] for k in ("id", "name", "description", "group")} for s in model.taxonomy()]


@router.get("/{handle}")
def twin(handle: str):
    attempts, source, catalog, t = _load(handle)
    names = {s["id"]: s["name"] for s in model.taxonomy()}
    return {
        "handle": handle,
        "skills": {s: round(r) for s, r in sorted(t.ratings.items(), key=lambda kv: kv[1])},
        "weakest": t.weakest(3),
        "recommended": model.recommend(t, attempts, catalog),
        # extras for the dashboard
        "skill_names": names,
        "evidence": t.seen,
        "attempted": len(attempts),
        "solved": sum(a["solved"] for a in attempts),
        "source": source,
    }


@router.get("/{handle}/predict/{problem_id}")
def predict(handle: str, problem_id: str):
    _, _, catalog, t = _load(handle)
    if problem_id in catalog:
        p = catalog[problem_id]
        rating, skills = p["rating"], model.skills_for(p)
    else:
        try:
            dp = problems.load(problem_id)  # one of our own demo problems
        except problems.ProblemNotFound:
            raise HTTPException(404, f"unknown problem '{problem_id}'")
        rating, skills = dp.rating or 1200, dp.micro_skills
    return {"p_solve": round(t.p_solve(rating, skills), 3), "rating": rating, "micro_skills": skills}
