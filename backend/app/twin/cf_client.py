"""Minimal Codeforces API client: user.status, contest.list and problemset.problems.

* Every response is cached as JSON in backend/.cache/cf/.
* Requests are rate-limited to 1 per 2 seconds (Codeforces asks for this).
* If Codeforces is down or slow, the last cached copy is served.
* DEMO_MODE=1 serves the cache first, so the live demo never needs the network.
"""
from __future__ import annotations

import json
import os
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from .paths import CF_CACHE_DIR, demo_mode

CF_BASE = "https://codeforces.com/api"
MIN_INTERVAL_S = 2.0
TIMEOUT_S = 20
USER_TTL_S = 15 * 60
PROBLEMSET_TTL_S = 24 * 60 * 60
CONTEST_LIST_TTL_S = 24 * 60 * 60

HANDLE_RE = re.compile(r"^[A-Za-z0-9_.\-]{2,24}$")

_lock = threading.Lock()
_last_request = 0.0


class CFError(Exception):
    """Base error for the Codeforces client."""


class HandleNotFound(CFError):
    """Codeforces says the handle does not exist."""


class CFUnavailable(CFError):
    """Codeforces could not be reached and there is no cached copy."""


def _ssl_context() -> ssl.SSLContext:
    # python.org builds on macOS often lack root certificates; certifi fixes that.
    try:
        import certifi  # type: ignore

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:  # pragma: no cover - certifi missing
        return ssl.create_default_context()


def _throttle() -> None:
    global _last_request
    with _lock:
        wait = MIN_INTERVAL_S - (time.monotonic() - _last_request)
        if wait > 0:
            time.sleep(wait)
        _last_request = time.monotonic()


def _cache_path(key: str):
    safe = re.sub(r"[^A-Za-z0-9_.\-]", "_", key)
    return CF_CACHE_DIR / f"{safe}.json"


def _read_cache(key: str) -> tuple[Any, float] | None:
    path = _cache_path(key)
    try:
        blob = json.loads(path.read_text())
        return blob["result"], float(blob["fetched_at"])
    except (OSError, ValueError, KeyError):
        return None


def _write_cache(key: str, result: Any) -> None:
    CF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = _cache_path(key)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"fetched_at": time.time(), "result": result}))
    os.replace(tmp, path)


def _fetch(method: str, params: dict[str, Any]) -> Any:
    url = f"{CF_BASE}/{method}?{urllib.parse.urlencode(params)}"
    _throttle()
    req = urllib.request.Request(url, headers={"User-Agent": "SPAR/1.0 (hackathon training tool)"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S, context=_ssl_context()) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # Codeforces answers 400 with a JSON body, e.g. for unknown handles.
        try:
            body = json.loads(e.read().decode("utf-8"))
        except Exception:
            raise CFUnavailable(f"Codeforces returned HTTP {e.code}") from e
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        raise CFUnavailable(f"Could not reach Codeforces: {e}") from e

    if body.get("status") != "OK":
        comment = str(body.get("comment", ""))
        if "not found" in comment.lower():
            raise HandleNotFound(comment)
        raise CFUnavailable(comment or "Codeforces returned an error")
    return body["result"]


def _get(method: str, params: dict[str, Any], key: str, ttl_s: float) -> tuple[Any, str]:
    """Returns (result, source) where source is "live" or "cache"."""
    cached = _read_cache(key)
    if cached is not None:
        result, fetched_at = cached
        if demo_mode() or time.time() - fetched_at < ttl_s:
            return result, "cache"
    try:
        result = _fetch(method, params)
    except HandleNotFound:
        raise
    except CFUnavailable:
        if cached is not None:
            return cached[0], "cache"
        raise
    _write_cache(key, result)
    return result, "live"


def user_status(handle: str) -> tuple[list[dict], str]:
    """All submissions of a user (newest first, as Codeforces returns them)."""
    if not HANDLE_RE.match(handle):
        raise HandleNotFound(f"Invalid handle: {handle}")
    return _get("user.status", {"handle": handle}, f"user_status_{handle.lower()}", USER_TTL_S)


def contest_list() -> tuple[list[dict], str]:
    """All non-gym contests: id, name, durationSeconds, startTimeSeconds, phase, ..."""
    return _get("contest.list", {"gym": "false"}, "contest_list", CONTEST_LIST_TTL_S)


def problemset() -> tuple[dict, str]:
    """{"problems": [...], "problemStatistics": [...]} for the whole problemset."""
    return _get("problemset.problems", {}, "problemset", PROBLEMSET_TTL_S)
