import json

from fastapi.testclient import TestClient

from app import llm
from app.main import app
from app.paths import DEMO_PROBLEMS

client = TestClient(app)
BUGGY = (DEMO_PROBLEMS / "sum2" / "buggy_overflow.cpp").read_text()
REF = (DEMO_PROBLEMS / "sum2" / "ref.cpp").read_text()

FAKE = {
    "assumptions": [
        {"id": "a1", "description": "The running sum fits in a 32-bit int.", "line": 6, "category": "overflow"},
        {"id": "a2", "description": "n is at least 1.", "line": 5, "category": "boundary"},
    ],
    "tests": [
        {"assumption_id": "a1", "input": "3\n1000000000 1000000000 1000000000\n"},
        {"assumption_id": "a2", "input": "0\n\n"},  # invalid: n >= 1. Must be dropped.
        {"assumption_id": "a2", "input": "1\\n5"},  # escaped newline, should still work
    ],
}


def _fake_llm(monkeypatch, seen):
    def fake(name, variables, required=(), extra=""):
        seen.append(variables)
        return json.loads(json.dumps(FAKE))
    monkeypatch.setattr(llm, "call_json", fake)


def test_redteam_breaks_overflow(monkeypatch):
    seen = []
    _fake_llm(monkeypatch, seen)
    r = client.post("/redteam", json={"problem_id": "sum2", "code": BUGGY})
    assert r.status_code == 200, r.text
    body = r.json()
    assert "BUG" not in seen[0]["code_with_line_numbers"]  # answer key never reaches the model
    assert body["summary"]["invalid_dropped"] == 1
    assert all(t["input"].split()[0] != "0" for t in body["tests"])
    a1 = [t for t in body["tests"] if t["assumption_id"] == "a1"][0]
    assert a1["broke"] and a1["verdict"] == "WA" and a1["expected"] == "3000000000"
    assert {a["id"]: a["confirmed"] for a in body["assumptions"]} == {"a1": True, "a2": False}
    assert body["tests"][0]["broke"]
    assert "long long" not in json.dumps(body)  # nothing that looks like the fix


def test_redteam_correct_code_has_no_breaks(monkeypatch):
    _fake_llm(monkeypatch, [])
    body = client.post("/redteam", json={"problem_id": "sum2", "code": REF}).json()
    assert body["summary"]["broken"] == 0 and body["summary"]["total"] >= 3


def test_redteam_survives_llm_outage(monkeypatch):
    def boom(*a, **k):
        raise llm.LLMError("offline")
    monkeypatch.setattr(llm, "call_json", boom)
    body = client.post("/redteam", json={"problem_id": "sum2", "code": BUGGY}).json()
    assert body["assumptions"] == [] and body["warnings"]
    assert any(t["source"] == "stress" and t["broke"] for t in body["tests"])


def test_redteam_compile_error():
    r = client.post("/redteam", json={"problem_id": "sum2", "code": "int main( {"})
    assert r.status_code == 422 and "does not compile" in r.json()["error"]


def test_attempts_are_clean():
    a = client.get("/problems/sum2/attempts").json()
    assert a[0]["name"] == "buggy_overflow" and "BUG" not in a[0]["code"]


def test_every_redteam_test_says_what_it_targets(monkeypatch):
    _fake_llm(monkeypatch, [])
    body = client.post("/redteam", json={"problem_id": "sum2", "code": BUGGY}).json()
    assert body["tests"] and all(t["targets"] for t in body["tests"])
    a1 = [t for t in body["tests"] if t["assumption_id"] == "a1"][0]
    assert a1["targets"] == "The running sum fits in a 32-bit int."


def test_setter_matrix(monkeypatch, tmp_path):
    from app import setter
    monkeypatch.setattr(setter, "SETTER_CACHE", tmp_path)
    _fake_llm(monkeypatch, [])
    r = client.post("/redteam/setter", json={"problem_id": "sum2", "refresh": True})
    assert r.status_code == 200, r.text
    body = r.json()
    names = [c["name"] for c in body["candidates"]]
    assert names == ["buggy_overflow", "ref"]
    assert body["kill_rate"] == 1.0 and body["coverage_gap"] == []
    by = {c["name"]: c for c in body["per_candidate"]}
    assert by["buggy_overflow"]["killed"] and by["buggy_overflow"]["counterexample"]["verdict"] == "WA"
    assert not by["ref"]["killed"]
    assert all(t["targets"] and set(t["results"]) == set(names) for t in body["tests"])
    assert any(t["source"] == "llm" for t in body["tests"])
    assert list(tmp_path.glob("sum2-*.json"))  # cached for DEMO_MODE


def test_setter_without_llm_is_not_cached(monkeypatch, tmp_path):
    from app import setter
    monkeypatch.setattr(setter, "SETTER_CACHE", tmp_path)

    def boom(*a, **k):
        raise llm.LLMError("offline")
    monkeypatch.setattr(llm, "call_json", boom)
    body = client.post("/redteam/setter", json={"problem_id": "sum2"}).json()
    assert body["warnings"] and body["kill_rate"] == 1.0
    assert not list(tmp_path.glob("*.json"))
