"""Free-tier deployment behaviour: stored variants, MUTATE_TESTS, seed cache, cache always served."""
import json

from app import llm, mutate, problems, seed_cache
from tests.test_mutate import GOOD, client, sandbox  # noqa: F401  (fixture)


def test_verified_variant_is_reused(sandbox):  # noqa: F811
    queue, _ = sandbox
    calls = queue(GOOD)
    first = client.post("/mutate", json={"problem_id": "sum2", "weak_skill": "sk_test", "n_tests": 200}).json()
    assert first["status"] == "verified" and len(calls) == 1
    again = client.post("/mutate", json={"problem_id": "sum2", "weak_skill": "sk_test"}).json()
    assert again["variant_id"] == first["variant_id"] and len(calls) == 1  # no model call, no verification
    other = client.post("/mutate", json={"problem_id": "ksum", "weak_skill": "sk_test", "n_tests": 200}).json()
    assert len(calls) == 2 and other["variant_id"] != first["variant_id"]  # different base problem


def test_mutate_tests_env(monkeypatch):
    monkeypatch.setenv("MUTATE_TESTS", "250")
    assert mutate.default_tests() == 250
    monkeypatch.setenv("MUTATE_TESTS", "junk")
    assert mutate.default_tests() == 1000


def test_seed_restore(monkeypatch, tmp_path):
    seed, cache = tmp_path / "seed", tmp_path / "cache"
    (seed / "llm").mkdir(parents=True)
    (seed / "llm" / "a.json").write_text("{}")
    (cache / "llm").mkdir(parents=True)
    (cache / "llm" / "b.json").write_text("{}")
    monkeypatch.setattr(seed_cache, "SEED", seed)
    monkeypatch.setattr(seed_cache, "CACHE", cache)
    assert seed_cache.restore() == 1 and (cache / "llm" / "a.json").exists()
    assert seed_cache.restore() == 0  # never overwrites


def test_cache_served_without_demo_mode(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "LLM_CACHE", tmp_path)
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.delenv("LLM_REFRESH", raising=False)
    prompt = llm.render(llm.load_prompt("divergence"), {
        "statement": "s", "ref_solution_hidden": "r", "wrong_code_with_line_numbers": "w", "failing_input": "",
    })
    llm._cache_path(prompt).write_text(json.dumps({"response": {"from": "cache"}}))

    def boom(*a, **k):
        raise AssertionError("model called despite a cache hit")
    monkeypatch.setattr(llm, "_ask", boom)
    out = llm.call_json("divergence", {
        "statement": "s", "ref_solution_hidden": "r", "wrong_code_with_line_numbers": "w", "failing_input": "",
    })
    assert out == {"from": "cache"}


def test_demo_mode_never_builds_a_setter_matrix(monkeypatch, tmp_path):
    from app import setter
    monkeypatch.setattr(setter, "SETTER_CACHE", tmp_path)  # nothing precomputed
    monkeypatch.setenv("DEMO_MODE", "1")

    def boom(*a, **k):
        raise AssertionError("heavy work started in DEMO_MODE")
    monkeypatch.setattr(setter, "Judge", boom)
    r = client.post("/redteam/setter", json={"problem_id": "p1_boundary"})
    assert r.status_code == 409 and "run SPAR locally" in r.json()["error"]


def test_demo_mode_serves_a_precomputed_setter_matrix(monkeypatch, tmp_path):
    from app import setter
    monkeypatch.setattr(setter, "SETTER_CACHE", tmp_path)
    monkeypatch.setenv("DEMO_MODE", "1")
    p = problems.load("p1_boundary")
    wrong, ref = setter.candidate_files(p)
    from app import usercode
    codes = {f.stem: usercode.clean(f.read_text()) for f in wrong + [ref]}
    (tmp_path / f"p1_boundary-{setter._fingerprint(p, codes)}.json").write_text(json.dumps({"killed": 2}))
    r = client.post("/redteam/setter", json={"problem_id": "p1_boundary"})
    assert r.status_code == 200 and r.json() == {"killed": 2, "cached": True}


def test_demo_mode_mutator_without_variant(sandbox, monkeypatch):  # noqa: F811
    queue, _ = sandbox
    calls = queue(GOOD)
    monkeypatch.setenv("DEMO_MODE", "1")
    r = client.post("/mutate", json={"problem_id": "sum2", "weak_skill": "sk_test"})
    assert r.status_code == 409 and "run SPAR locally" in r.json()["error"] and calls == []


def test_demo_account_survives_a_wiped_disk(monkeypatch, tmp_path):
    from app import auth
    monkeypatch.setattr(auth, "AUTH_DIR", tmp_path / "auth")  # empty, like a fresh Render deploy
    assert auth.ensure_demo_account() is True
    assert auth.ensure_demo_account() is False  # already fine: not rewritten
    r = client.post("/auth/login", json={"username": "demo", "password": "spar-demo-2026"})
    assert r.status_code == 200 and r.json()["user"]["handle"] == "spar_demo"
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {r.json()['token']}"})
    assert me.json()["username"] == "demo"
    assert client.post("/auth/login", json={"username": "demo", "password": "wrong"}).status_code == 401
    # someone tampered with the stored account: startup repairs it
    users = json.loads((tmp_path / "auth" / "users.json").read_text())
    users["demo"]["hash"] = "0" * 64
    (tmp_path / "auth" / "users.json").write_text(json.dumps(users))
    assert auth.ensure_demo_account() is True
    assert client.post("/auth/login", json={"username": "demo", "password": "spar-demo-2026"}).status_code == 200
