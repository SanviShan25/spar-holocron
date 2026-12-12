"""Contest forensics endpoint.

GET /forensics/{handle} -> per-contest breakdown, rating-bucket rates, time pressure,
                           last-10-contest trend and plain-English evidence.
Pure computation over Codeforces user.status + contest.list (cached, 1 request / 2 s).
"""
from fastapi import APIRouter, HTTPException

from app.twin import cf_client

from .analysis import forensics

router = APIRouter(prefix="/forensics", tags=["forensics"])


@router.get("/{handle}")
def get_forensics(handle: str) -> dict:
    if not cf_client.HANDLE_RE.match(handle):
        raise HTTPException(status_code=400, detail="That doesn't look like a Codeforces handle.")
    try:
        subs, src_subs = cf_client.user_status(handle)
        contests, src_contests = cf_client.contest_list()
    except cf_client.HandleNotFound as e:
        raise HTTPException(status_code=404, detail=f"No Codeforces user named '{handle}'. Check the spelling.") from e
    except cf_client.CFError as e:
        raise HTTPException(
            status_code=503,
            detail="Codeforces can't be reached right now and this handle isn't cached yet. Try again in a minute.",
        ) from e
    out = forensics(handle, subs, contests)
    out["source"] = {"user_status": src_subs, "contest_list": src_contests}
    return out
