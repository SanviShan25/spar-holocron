import uuid

from fastapi.testclient import TestClient

from app import auth
from app.main import app

client = TestClient(app)


def test_signup_login_me(monkeypatch, tmp_path):
    monkeypatch.setattr(auth, "AUTH_DIR", tmp_path)
    monkeypatch.setattr(auth, "_secret_cache", None)
    name = "u" + uuid.uuid4().hex[:8]
    r = client.post("/auth/signup", json={"username": name, "password": "hunter22", "handle": "tourist"})
    assert r.status_code == 200, r.text
    assert r.json()["user"] == {"username": name, "name": name, "handle": "tourist"}
    assert "hunter22" not in (tmp_path / "users.json").read_text()  # only the hash is stored

    assert client.post("/auth/signup", json={"username": name, "password": "xxxxxx"}).status_code == 409
    assert client.post("/auth/login", json={"username": name, "password": "wrong!"}).status_code == 401
    assert client.post("/auth/login", json={"username": "nobody_here", "password": "wrong!"}).status_code == 401

    tok = client.post("/auth/login", json={"username": name.upper(), "password": "hunter22"}).json()["token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {tok}"})
    assert me.status_code == 200 and me.json()["handle"] == "tourist"
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {tok}x"}).status_code == 401
    assert client.get("/auth/me").status_code == 401


def test_demo_login(monkeypatch, tmp_path):
    monkeypatch.setattr(auth, "AUTH_DIR", tmp_path)
    monkeypatch.setattr(auth, "_secret_cache", None)
    s = client.post("/auth/demo").json()
    assert s["user"]["handle"] == "spar_demo"
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {s['token']}"}).json()["username"] == "demo"


def test_engine_stays_open():
    # login is for the UI; existing endpoints must keep working without a token
    assert client.get("/problems").status_code == 200
