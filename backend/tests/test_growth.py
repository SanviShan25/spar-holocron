import shutil

import pytest
from fastapi.testclient import TestClient

from app import llm
from app.growth import store
from app.main import app
from app.paths import DEMO_PROBLEMS

client = TestClient(app)


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    # no API key in CI: every LLM call fails, so we exercise the offline fallbacks
    def boom(*a, **k):
        raise llm.LLMError("offline")
    monkeypatch.setattr(llm, "call_json", boom)
    monkeypatch.setattr(store, "USERS", tmp_path / "users")
    yield
    shutil.rmtree(tmp_path, ignore_errors=True)


def src(name):
    return (DEMO_PROBLEMS / name).read_text()


@pytest.mark.parametrize("wrong,pid,cat", [
    ("stamps/buggy_reset.cpp", "stamps", "reset_multitest"),
    ("stamps/buggy_quadratic.cpp", "stamps", "complexity"),
    ("ksum/buggy_overflow.cpp", "ksum", "overflow"),
    ("pairgap/buggy_n1.cpp", "pairgap", "boundary"),
    ("coins/wrong_greedy.cpp", "coins", "wrong_greedy"),
])
def test_genome_offline_classifier(wrong, pid, cat):
    r = client.post("/genome/record", json={"handle": "t1", "problem_id": pid,
                                            "wrong_code": src(wrong), "ac_code": src(f"{pid}/ref.cpp")})
    assert r.json()["category"] == cat
    g = client.get("/genome/t1").json()
    assert g["categories"][cat] == 1
    # recording a bug schedules a re-solve card
    assert any(i["item_id"] == f"rev_resolve_{pid}" for i in store.load("t1")["revision"].values())


def test_precheck_points_without_fixing():
    w = client.post("/genome/precheck", json={"handle": "t2", "code": src("ksum/buggy_overflow.cpp")}).json()["warnings"]
    assert w and w[0]["category"] == "overflow" and "?" in w[0]["message"]
    assert "long long" not in str(w)
    assert client.post("/genome/precheck", json={"handle": "t2", "code": src("stamps/ref.cpp")}).json()["warnings"] == []


def test_notes_flow():
    n = client.post("/notes/draft", json={"handle": "t3", "problem_id": "stamps", "code": src("stamps/ref.cpp")}).json()
    assert n["draft"] and n["key_observation"] and n["revise_question"]
    saved = client.put(f"/notes/{n['note_id']}", json={"handle": "t3", "title": "undo what you touched"}).json()
    assert saved["title"] == "undo what you touched" and not saved["draft"]
    assert len(client.get("/notes/t3?q=TOUCHED").json()) == 1
    assert len(client.get("/notes/t3?skill=sk_dsu").json()) == 0


def test_quiz_and_revision():
    q = client.get("/quiz/t4?n=5").json()
    assert q["source"] == "bank" and len(q["questions"]) == 5
    client.post("/quiz/t4/answer", json={"question": q["questions"][0], "correct": False})
    item_id = f"rev_{q['questions'][0]['id']}"
    assert item_id in store.load("t4")["revision"]
    r = client.post("/revise/t4/review", json={"item_id": item_id, "grade": 5}).json()
    assert r["interval_days"] == 1
    assert client.post("/revise/t4/review", json={"item_id": "nope", "grade": 3}).status_code == 404


def test_seeded_demo_user_and_report():
    today = client.get("/revise/spar_demo/today").json()
    assert today["due_count"] >= 3
    rep = client.get("/report/spar_demo/weekly").json()
    assert rep["summary"] and rep["plan"]
    assert client.get("/company/insights").json()["heatmap"]
