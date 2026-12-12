"""Accounts for the web app: sign up, log in, who am I.

Deliberately small: users live in backend/.data/auth/users.json, passwords are salted PBKDF2-SHA256,
and the token is an HMAC-signed {username, expiry} blob, so there's no session table to keep.
The engine endpoints stay open; login decides who you are in the UI (and which Codeforces handle
the Twin and growth features use), it doesn't guard the API.

AUTH_SECRET in the environment signs tokens; without it a random secret is kept in .data/auth/secret.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from .paths import BACKEND

router = APIRouter(prefix="/auth")

AUTH_DIR = BACKEND / ".data" / "auth"
TOKEN_TTL_S = 7 * 24 * 3600
PBKDF2_ROUNDS = 200_000
DEMO_USER = {"username": "demo", "handle": "spar_demo", "name": "Demo account"}
DEMO_PASSWORD = "spar-demo-2026"  # public on purpose: shown on the login page for evaluators

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.\-]{3,32}$")
_lock = threading.Lock()


class SignupReq(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=200)
    handle: str = Field("", max_length=40)
    name: str = Field("", max_length=60)


class LoginReq(BaseModel):
    username: str = Field(min_length=1, max_length=32)
    password: str = Field(min_length=1, max_length=200)


@router.post("/signup")
def signup(req: SignupReq):
    username = req.username.strip().lower()
    if not _USERNAME_RE.match(username):
        raise HTTPException(422, "Username: 3-32 letters, digits, _ . or -")
    if username == DEMO_USER["username"]:
        raise HTTPException(409, "That username is taken")
    with _lock:
        users = _load()
        if username in users:
            raise HTTPException(409, "That username is taken")
        salt = secrets.token_hex(16)
        users[username] = {
            "username": username,
            "name": req.name.strip() or username,
            "handle": req.handle.strip() or DEMO_USER["handle"],
            "salt": salt,
            "hash": _hash(req.password, salt),
            "created_at": int(time.time()),
        }
        _save(users)
    return _session(users[username])


@router.post("/login")
def login(req: LoginReq):
    username = req.username.strip().lower()
    user = _load().get(username)
    # compare even when the user doesn't exist, so timing doesn't reveal which usernames are real
    salt = user["salt"] if user else "0" * 32
    ok = hmac.compare_digest(_hash(req.password, salt), user["hash"] if user else "")
    if not user or not ok:
        raise HTTPException(401, "Wrong username or password")
    return _session(user)


@router.post("/demo")
def demo():
    """One click into the seeded spar_demo account, for judges and the demo video."""
    return _session(DEMO_USER)


@router.get("/me")
def me(authorization: str = Header("")):
    username = verify(authorization.removeprefix("Bearer ").strip())
    if not username:
        raise HTTPException(401, "Not logged in")
    if username == DEMO_USER["username"]:
        return _public(DEMO_USER)
    user = _load().get(username)
    if not user:
        raise HTTPException(401, "Not logged in")
    return _public(user)


class HandleReq(BaseModel):
    handle: str = Field(min_length=1, max_length=40)


@router.put("/me/handle")
def set_handle(req: HandleReq, authorization: str = Header("")):
    username = verify(authorization.removeprefix("Bearer ").strip())
    if not username:
        raise HTTPException(401, "Not logged in")
    if username == DEMO_USER["username"]:
        return _public({**DEMO_USER, "handle": req.handle.strip()})
    with _lock:
        users = _load()
        if username not in users:
            raise HTTPException(401, "Not logged in")
        users[username]["handle"] = req.handle.strip()
        _save(users)
    return _public(users[username])


def ensure_demo_account() -> bool:
    """Create (or repair) the stored demo account so demo / spar-demo-2026 works with the normal login.

    Called on every startup: Render's free tier wipes backend/.data on each deploy.
    Returns True if it had to write the account.
    """
    name = DEMO_USER["username"]
    with _lock:
        users = _load()
        u = users.get(name)
        if u and u.get("handle") == DEMO_USER["handle"] and u.get("salt") and \
                hmac.compare_digest(_hash(DEMO_PASSWORD, u["salt"]), u.get("hash", "")):
            return False
        salt = secrets.token_hex(16)
        users[name] = {
            **DEMO_USER,
            "salt": salt,
            "hash": _hash(DEMO_PASSWORD, salt),
            "created_at": (u or {}).get("created_at", int(time.time())),
        }
        _save(users)
    return True


# tokens

def issue(username: str) -> str:
    body = _b64(json.dumps({"u": username, "exp": int(time.time()) + TOKEN_TTL_S}).encode())
    return f"{body}.{_sign(body)}"


def verify(token: str) -> str | None:
    try:
        body, sig = token.split(".", 1)
        if not hmac.compare_digest(sig, _sign(body)):
            return None
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if data.get("exp", 0) < time.time():
            return None
        return data.get("u")
    except (ValueError, TypeError):
        return None


def _sign(body: str) -> str:
    return _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


_secret_cache: bytes | None = None


def _secret() -> bytes:
    global _secret_cache
    if os.environ.get("AUTH_SECRET"):
        return os.environ["AUTH_SECRET"].encode()
    if _secret_cache is None:
        path = AUTH_DIR / "secret"
        with _lock:
            if not path.exists():
                AUTH_DIR.mkdir(parents=True, exist_ok=True)
                path.write_text(secrets.token_hex(32))
            _secret_cache = path.read_text().strip().encode()
    return _secret_cache


# storage

def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), PBKDF2_ROUNDS).hex()


def _load() -> dict:
    path = AUTH_DIR / "users.json"
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def _save(users: dict):
    AUTH_DIR.mkdir(parents=True, exist_ok=True)
    tmp = AUTH_DIR / "users.json.tmp"
    tmp.write_text(json.dumps(users, indent=1))
    os.replace(tmp, AUTH_DIR / "users.json")


def _public(user: dict) -> dict:
    return {"username": user["username"], "name": user.get("name") or user["username"], "handle": user["handle"]}


def _session(user: dict) -> dict:
    return {"token": issue(user["username"]), "user": _public(user)}
