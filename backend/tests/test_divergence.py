import pytest
from fastapi.testclient import TestClient

from app import divergence, llm
from app.main import app
from app.paths import DEMO_PROBLEMS

client = TestClient(app)
BUGGY = (DEMO_PROBLEMS / "sum2" / "buggy_overflow.cpp").read_text()

CLEAN = {"divergence_line": 6, "wrong_decision": "The running total is stored in a type that is too small.",
         "question": "What is the largest value your total can reach with n = 200000?"}
LEAKY = {"divergence_line": 6, "wrong_decision": "Use long long.",
         "question": "What if you wrote `long long s = 0;` instead?"}


def _queue(monkeypatch, *answers):
    seen = []

    def fake(name, variables, required=(), extra=""):
        seen.append((variables, extra))
        return dict(answers[min(len(seen), len(answers)) - 1])
    monkeypatch.setattr(llm, "call_json", fake)
    return seen


def test_clean_answer(monkeypatch):
    seen = _queue(monkeypatch, CLEAN)
    r = client.post("/divergence", json={"problem_id": "sum2", "wrong_code": BUGGY}).json()
    assert r["divergence_line"] == 6 and r["question"].endswith("?")
    # no failing input was passed, so the coach found one itself via stress
    assert r["failing_input"] and seen[0][0]["failing_input"] == r["failing_input"]
    assert "BUG" not in seen[0][0]["wrong_code_with_line_numbers"]


def test_retries_when_code_leaks(monkeypatch):
    seen = _queue(monkeypatch, LEAKY, CLEAN)
    r = client.post("/divergence", json={"problem_id": "sum2", "wrong_code": BUGGY, "failing_input": "3\n2000000000 0 0\n"}).json()
    assert r["question"] == CLEAN["question"]
    assert seen[1][1] == divergence.STRICT


def test_refuses_after_two_leaks(monkeypatch):
    _queue(monkeypatch, LEAKY, LEAKY)
    r = client.post("/divergence", json={"problem_id": "sum2", "wrong_code": BUGGY, "failing_input": "1\n1\n"})
    assert r.status_code == 503 and "code" in r.json()["error"]


def test_bad_line_is_dropped(monkeypatch):
    _queue(monkeypatch, {**CLEAN, "divergence_line": 999})
    r = client.post("/divergence", json={"problem_id": "sum2", "wrong_code": BUGGY, "failing_input": "1\n1\n"}).json()
    assert r["divergence_line"] is None


@pytest.mark.parametrize("text,is_code", [
    ("What happens to your total when every number is a billion?", False),
    ("Why did you pick int for the sum?", False),
    ("Try for (int i = 0; i < n; i++)", True),
    ("```cpp\nx\n```", True),
    ("Did you consider s += x overflowing?", True),
    ("Think about #include <climits>", True),
])
def test_code_detector(text, is_code):
    assert divergence.looks_like_code(text) is is_code


def test_offline_fallback_when_llm_down(monkeypatch):
    def boom(*a, **k):
        raise llm.LLMError("offline")
    monkeypatch.setattr(llm, "call_json", boom)
    r = client.post("/divergence", json={"problem_id": "sum2", "wrong_code": BUGGY, "failing_input": "1\n1\n"}).json()
    assert r["source"] == "offline" and r["divergence_line"] == 7
    assert r["question"].endswith("?") and not divergence.looks_like_code(r["question"])
