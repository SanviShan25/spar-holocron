"""Five-question quizzes built from the user's own mistakes.

With the LLM we get fresh questions about their actual notes and bugs. Without it we draw from
data/quiz_bank.json, weighted towards the categories in their genome.
"""
import hashlib
import json
import random
import time
from collections import Counter

from .. import llm
from ..paths import DATA


def _bank() -> list:
    return json.loads((DATA / "quiz_bank.json").read_text())


def _valid(q) -> bool:
    return (isinstance(q, dict) and isinstance(q.get("question"), str) and isinstance(q.get("options"), list)
            and len(q["options"]) == 4 and isinstance(q.get("answer_index"), int) and 0 <= q["answer_index"] < 4)


def make(data: dict, n: int = 5) -> dict:
    counts = Counter(g["category"] for g in data["genome"])
    mistakes = [f"{g['category']}: {g['description']}" for g in data["genome"][-10:]]
    notes = [f"{x['title']}: {x.get('key_observation', '')}" for x in data["notes"][-6:]]

    if mistakes or notes:
        try:
            res = llm.call_json("quiz", {"mistakes": "\n".join(mistakes) or "(none yet)",
                                         "notes": "\n".join(notes) or "(none yet)", "n": str(n)},
                                required=("questions",))
            qs = [q for q in res.get("questions", []) if _valid(q)][:n]
            if len(qs) >= max(3, n - 1):
                for q in qs:
                    # stable id from the text, so a wrong answer schedules the same card every time
                    q["id"] = "ai_" + hashlib.sha1(q["question"].encode()).hexdigest()[:8]
                    q.setdefault("code", "")
                    q.setdefault("explanation", "")
                return {"questions": qs, "source": "ai"}
        except llm.LLMError:
            pass
    return {"questions": _from_bank(counts, n), "source": "bank"}


def _from_bank(counts: Counter, n: int) -> list:
    bank = _bank()
    # seeded per day so refreshing the page doesn't reshuffle the quiz mid-attempt
    rng = random.Random(int(time.time() // 86400))
    weights = [1 + 3 * counts.get(q["category"], 0) for q in bank]
    picked, pool = [], list(range(len(bank)))
    while pool and len(picked) < n:
        i = rng.choices(pool, weights=[weights[j] for j in pool])[0]
        pool.remove(i)
        picked.append(bank[i])
    return picked


def answer(data: dict, question: dict, correct: bool):
    data["quiz_log"].append({"question_id": question.get("id"), "category": question.get("category"),
                             "correct": bool(correct), "created_at": time.time()})
    if not correct:
        item_id = f"rev_{question.get('id')}"
        data["revision"].setdefault(item_id, {
            "item_id": item_id, "type": "quiz", "ref_id": question.get("id"),
            "title": question.get("question", "")[:90], "question": question,
            "ef": 2.5, "interval": 0, "reps": 0, "due": time.time() + 86400,
        })
