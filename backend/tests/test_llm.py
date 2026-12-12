import json
from types import SimpleNamespace

import pytest

from app import llm


class FakeClient:
    """Stands in for openai.OpenAI. Hands out the queued replies in order and records prompts."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        text = self.replies.pop(0)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


@pytest.fixture
def fake(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "LLM_CACHE", tmp_path)
    monkeypatch.setattr(llm, "PROMPTS", tmp_path / "no-prompts-here")

    def install(*replies):
        client = FakeClient(replies)
        monkeypatch.setattr(llm, "_client", client)
        return client

    return install


VARS = {"statement": "S", "ref_solution_hidden": "R", "wrong_code_with_line_numbers": "1 | x",
        "failing_input": ""}


def test_render_and_parse(fake):
    c = fake('{"divergence_line": 3, "wrong_decision": "w", "question": "q?"}')
    out = llm.call_json("divergence", VARS)
    assert out["divergence_line"] == 3
    sent = c.calls[0]
    assert sent["response_format"] == {"type": "json_object"} and sent["temperature"] == 0.2
    assert "{{" not in sent["messages"][1]["content"]


def test_retry_on_bad_json(fake):
    c = fake("not json at all", '{"a": 1}')
    assert llm.call_json("divergence", VARS, required=("a",)) == {"a": 1}
    assert len(c.calls) == 2


def test_gives_up_after_two_bad(fake):
    fake("nope", '{"wrong": 1}')
    with pytest.raises(llm.LLMError):
        llm.call_json("divergence", VARS, required=("a",))


def test_demo_mode_uses_cache(fake, monkeypatch):
    fake('{"a": 1}')
    llm.call_json("divergence", VARS)
    monkeypatch.setenv("DEMO_MODE", "1")
    c = fake()  # no replies queued: any real call would blow up
    assert llm.call_json("divergence", VARS) == {"a": 1}
    assert c.calls == []


def test_missing_variable(fake):
    with pytest.raises(llm.LLMError, match="failing_input"):
        llm.call_json("divergence", {k: v for k, v in VARS.items() if k != "failing_input"})


def test_number_lines():
    assert llm.number_lines("a\nb") == "1 | a\n2 | b"
    assert json.dumps(llm.number_lines("x\n" * 10)).count(" 1 | x") == 1
