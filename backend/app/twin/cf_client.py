"""Tiny Codeforces API client.

CF asks for at most ~1 request every 2 seconds, and venue wifi is unreliable, so:
  - every response is cached in .cache/cf/ (user history for an hour, the problemset for a day)
  - if the API is down we serve the stale cache, and if there is no cache at all we fall back to
    data/problem_skills.json (problems) and data/demo_users.json (seeded users)
  - DEMO_MODE=1 skips the network whenever any cached copy exists
"""
import json
import logging
import os
import threading
import time
import urllib.parse
import urllib.request

from ..paths import CACHE, DATA

log = logging.getLogger("spar.cf")

CF_CACHE = CACHE / "cf"
API = "https://codeforces.com/api/"
MIN_GAP_S = 2.1
TIMEOUT_S = 8
CONTEST_LIST_TTL_S = 24 * 60 * 60

_last_call = 0.0
_gap_lock = threading.Lock()


class CFUnavailable(Exception):
    pass


class UnknownHandle(Exception):
    pass


def _demo_mode() -> bool:
    return os.environ.get("DEMO_MODE", "0").strip() in ("1", "true", "yes")


def _get(method: str, params: dict, ttl_s: int):
    key = method + "_" + "_".join(f"{k}-{v}" for k, v in sorted(params.items()))
    key = "".join(c if c.isalnum() or c in "-_." else "_" for c in key)[:150]
    path = CF_CACHE / f"{key}.json"

    if path.exists():
        age = time.time() - path.stat().st_mtime
        if age < ttl_s or _demo_mode():
            return json.loads(path.read_text())

    try:
        data = _fetch(method, params)
    except UnknownHandle:
        raise
    except Exception as e:
        if path.exists():
            log.warning("CF %s failed (%s), using stale cache", method, e)
            return json.loads(path.read_text())
        raise CFUnavailable(str(e)) from e

    CF_CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))
    return data


def _fetch(method: str, params: dict):
    global _last_call
    with _gap_lock:
        wait = _last_call + MIN_GAP_S - time.time()
        if wait > 0:
            time.sleep(wait)
        _last_call = time.time()
    url = API + method + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "spar-trainer/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            body = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        # CF answers 400 with a JSON comment for unknown handles
        try:
            body = json.loads(e.read().decode())
        except ValueError:
            raise CFUnavailable(f"HTTP {e.code}") from e
    if body.get("status") != "OK":
        comment = body.get("comment", "")
        if "not found" in comment.lower():
            raise UnknownHandle(comment)
        raise CFUnavailable(comment or "CF returned an error")
    return body["result"]


# ---- contest forensics ---------------------------------------------------------------------

def user_status(handle: str) -> list[dict]:
    """Raw submissions, newest first. Same cache entry and TTL as attempts()."""
    return _get("user.status", {"handle": handle}, ttl_s=3600)


def contest_list() -> list[dict]:
    """All non-gym contests (id, name, durationSeconds, startTimeSeconds, ...)."""
    return _get("contest.list", {"gym": "false"}, ttl_s=CONTEST_LIST_TTL_S)


# ---- what the model needs ------------------------------------------------------------------

def catalog() -> dict:
    """problem_id -> {name, rating, tags, micro_skills?}. Rated problems only."""
    snapshot = json.loads((DATA / "problem_skills.json").read_text())["problems"]
    try:
        res = _get("problemset.problems", {}, ttl_s=24 * 3600)
    except CFUnavailable:
        return snapshot
    out = {}
    for p in res.get("problems", []):
        if "rating" not in p or "contestId" not in p:
            continue
        pid = f"{p['contestId']}{p['index']}"
        out[pid] = {"name": p["name"], "rating": p["rating"], "tags": p.get("tags", [])}
    for pid, p in snapshot.items():  # hand tagging wins over tag guessing
        out.setdefault(pid, {}).update(p)
    return out


def attempts(handle: str) -> tuple[list[dict], str]:
    """First-attempt history: [{problem_id, solved, time}] oldest first, plus where it came from."""
    demo = json.loads((DATA / "demo_users.json").read_text())
    if handle in demo:
        return demo[handle]["attempts"], "seeded"

    subs = _get("user.status", {"handle": handle}, ttl_s=3600)
    first, solved = {}, set()
    for s in subs:
        prob = s.get("problem", {})
        if "contestId" not in prob:
            continue
        pid = f"{prob['contestId']}{prob['index']}"
        t = s.get("creationTimeSeconds", 0)
        if pid not in first or t < first[pid]:
            first[pid] = t
        if s.get("verdict") == "OK":
            solved.add(pid)
    rows = [{"problem_id": pid, "solved": pid in solved, "time": t} for pid, t in first.items()]
    rows.sort(key=lambda r: r["time"])
    return rows, "codeforces"
