"""Spaced repetition (SM-2, the Anki algorithm) and the weekly report."""
import time
from collections import Counter

from ..twin import model as twin_model
from .genome import LABELS

DAY = 86400


def today(data: dict, limit: int = 12) -> dict:
    now = time.time()
    due = [i for i in data["revision"].values() if i.get("due", 0) <= now]
    due.sort(key=lambda i: i["due"])
    upcoming = sorted((i for i in data["revision"].values() if i.get("due", 0) > now), key=lambda i: i["due"])
    out = []
    for i in due[:limit]:
        row = {k: i[k] for k in ("item_id", "type", "ref_id", "title")}
        if i["type"] == "note":
            note = next((n for n in data["notes"] if n["note_id"] == i["ref_id"]), None)
            if note:
                row["prompt"] = note.get("revise_question")
                row["answer"] = note.get("key_observation")
        elif i["type"] == "quiz":
            row["question"] = i.get("question")
        elif i["type"] == "resolve":
            row["prompt"] = i.get("prompt") or "Solve it again from scratch, without looking at your old code."
        out.append(row)
    return {"items": out, "due_count": len(due),
            "next_due": upcoming[0]["due"] if upcoming else None}


def review(data: dict, item_id: str, grade: int) -> dict:
    item = data["revision"].get(item_id)
    if item is None:
        raise KeyError(item_id)
    grade = max(0, min(5, int(grade)))
    if grade < 3:
        item["reps"], item["interval"] = 0, 1
    else:
        item["reps"] += 1
        if item["reps"] == 1:
            item["interval"] = 1
        elif item["reps"] == 2:
            item["interval"] = 6
        else:
            item["interval"] = round(item["interval"] * item["ef"])
    item["ef"] = max(1.3, item["ef"] + 0.1 - (5 - grade) * (0.08 + (5 - grade) * 0.02))
    item["due"] = time.time() + item["interval"] * DAY
    item["last_grade"] = grade
    return {"next_due": item["due"], "interval_days": item["interval"]}


def add_resolve(data: dict, problem_id: str, title: str):
    item_id = f"rev_resolve_{problem_id}"
    data["revision"].setdefault(item_id, {
        "item_id": item_id, "type": "resolve", "ref_id": problem_id, "title": f"Re-solve: {title}",
        "ef": 2.5, "interval": 0, "reps": 0, "due": time.time() + 3 * DAY,
    })


def weekly(handle: str, data: dict, twin_weakest: list | None = None) -> dict:
    now = time.time()
    this_week = [g for g in data["genome"] if now - g.get("created_at", 0) <= 7 * DAY]
    last_week = [g for g in data["genome"] if 7 * DAY < now - g.get("created_at", 0) <= 14 * DAY]
    a, b = Counter(g["category"] for g in this_week), Counter(g["category"] for g in last_week)

    improved = [f"{LABELS[c]}: {b[c]} last week, {a.get(c, 0)} this week" for c in b if a.get(c, 0) < b[c]]
    still = [f"{LABELS[c]}: {a[c]} this week" for c, _ in a.most_common(3)]

    quiz = [q for q in data["quiz_log"] if now - q.get("created_at", 0) <= 7 * DAY]
    acc = round(100 * sum(q["correct"] for q in quiz) / len(quiz)) if quiz else None
    notes = [n for n in data["notes"] if now - n.get("created_at", 0) <= 7 * DAY]

    names = {s["id"]: s["name"] for s in twin_model.taxonomy()}
    plan = []
    if twin_weakest:
        plan.append(f"Run the Mutator on {names.get(twin_weakest[0], twin_weakest[0])}: two fresh variants, no hints.")
    if a:
        top = a.most_common(1)[0][0]
        plan.append(f"Before every submit, read the personal lint warnings; {LABELS[top].lower()} is still your top bug.")
    due = sum(1 for i in data["revision"].values() if i.get("due", 0) <= now + 7 * DAY)
    if due:
        plan.append(f"Clear {due} revision card{'s' if due != 1 else ''} this week, 10 minutes a day is enough.")
    if not plan:
        plan.append("Solve three problems at p_solve around 0.6 from your Twin's recommendations.")

    bits = [f"{len(this_week)} bug{'s' if len(this_week) != 1 else ''} logged this week (vs {len(last_week)} the week before)"]
    if notes:
        bits.append(f"{len(notes)} note{'s' if len(notes) != 1 else ''} written")
    if acc is not None:
        bits.append(f"quiz accuracy {acc}%")
    return {"summary": ", ".join(bits) + ".", "improved": improved, "still_weak": still, "plan": plan,
            "stats": {"bugs_this_week": len(this_week), "bugs_last_week": len(last_week),
                      "notes_this_week": len(notes), "quiz_accuracy": acc}}
