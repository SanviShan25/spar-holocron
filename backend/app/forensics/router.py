"""Contest forensics: GET /forensics/{handle}.

Per-contest breakdown, rating-bucket rates, time pressure, last-10-contest trend and
plain-English evidence. Pure computation over Codeforces user.status + contest.list
(cached in .cache/cf/, 1 request / 2 s, via twin.cf_client).
"""
import re

from fastapi import APIRouter, HTTPException

from ..twin import cf_client
from .analysis import forensics

router = APIRouter(prefix="/forensics")

_HANDLE = re.compile(r"^[A-Za-z0-9_.\-]{1,24}$")


@router.get("/{handle}")
def get_forensics(handle: str):
    if not _HANDLE.match(handle):
        raise HTTPException(400, "that doesn't look like a Codeforces handle")
    try:
        subs = cf_client.user_status(handle)
        contests = cf_client.contest_list()
    except cf_client.UnknownHandle:
        raise HTTPException(404, f"Codeforces has no user '{handle}'")
    except cf_client.CFUnavailable:
        raise HTTPException(503, "Codeforces is unreachable and this handle isn't cached. Try again in a minute.")
    return forensics(handle, subs, contests)
