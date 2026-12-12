"""Per-user JSON files in backend/.data/users/<handle>.json.

One file per user is plenty for a hackathon: a few hundred notes at most, and it means anyone
can open the file and see exactly what SPAR remembers about them.
"""
import json
import os
import re
import threading
import time
import uuid
from contextlib import contextmanager

from ..paths import BACKEND, DATA

USERS = BACKEND / ".data" / "users"
_HANDLE = re.compile(r"^[A-Za-z0-9_.\-]{1,24}$")
_locks: dict[str, threading.Lock] = {}
_guard = threading.Lock()


class BadHandle(ValueError):
    pass


def _empty() -> dict:
    return {"notes": [], "genome": [], "quiz_log": [], "revision": {}}


def _path(handle: str):
    if not _HANDLE.match(handle or ""):
        raise BadHandle(handle)
    return USERS / f"{handle.lower()}.json"


def _lock(handle: str) -> threading.Lock:
    with _guard:
        return _locks.setdefault(handle.lower(), threading.Lock())


def load(handle: str) -> dict:
    path = _path(handle)
    if path.exists():
        data = json.loads(path.read_text())
        for k, v in _empty().items():
            data.setdefault(k, v)
        return data
    return _seed(handle)


def save(handle: str, data: dict):
    path = _path(handle)
    USERS.mkdir(parents=True, exist_ok=True)
    # unique per write: parallel requests seeding the same user used to collide on one .tmp file
    tmp = path.with_suffix(f".{uuid.uuid4().hex[:8]}.tmp")
    tmp.write_text(json.dumps(data, indent=1))
    os.replace(tmp, path)


@contextmanager
def edit(handle: str):
    """with store.edit(h) as d: ... -> loads, lets you mutate, saves. Serialised per user."""
    with _lock(handle):
        data = load(handle)
        yield data
        save(handle, data)


def _seed(handle: str) -> dict:
    """Demo handles start with two weeks of history so the pages aren't empty on stage."""
    seed_file = DATA / "demo_growth.json"
    if seed_file.exists():
        seeds = json.loads(seed_file.read_text())
        if handle in seeds:
            data = {**_empty(), **seeds[handle]}
            # seed timestamps are "days ago", turn them into real times relative to now
            now = time.time()
            for key in ("notes", "genome", "quiz_log"):
                for row in data[key]:
                    if "days_ago" in row:
                        row["created_at"] = now - row.pop("days_ago") * 86400
            for item in data["revision"].values():
                if "due_in_days" in item:
                    item["due"] = now + item.pop("due_in_days") * 86400
            save(handle, data)
            return data
    return _empty()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"
