"""Auto-drafted revision notes. The student edits and saves them; we only write the first draft."""
import json
import re
import time

from .. import llm, problems, usercode
from ..twin import model as twin_model
from . import store

FIELDS = ("title", "key_observation", "mistake_fixed", "complexity", "skills", "revise_question")


def draft(handle: str, problem_id: str, code: str, redteam: dict | None) -> dict:
    p = problems.load(problem_id)
    code = usercode.clean(code)
    skills = {s["id"]: s["description"] for s in twin_model.taxonomy()}
    rt = _redteam_summary(redteam)
    try:
        data = llm.call_json("notes", {
            "statement": p.statement,
            "code": code,
            "redteam": rt or "(nothing)",
            "skills": json.dumps(skills),
        }, required=("title", "key_observation"))
        note = {k: data.get(k, "") for k in FIELDS}
        note["skills"] = [s for s in (data.get("skills") or []) if s in skills] or p.micro_skills
    except llm.LLMError:
        note = _offline(p, code, redteam, skills)

    note.update(note_id=store.new_id("note"), problem_id=problem_id, problem_title=p.title,
                created_at=time.time(), draft=True)
    with store.edit(handle) as d:
        d["notes"].append(note)
    return note


def _redteam_summary(rt: dict | None) -> str:
    if not rt:
        return ""
    confirmed = [a["description"] for a in rt.get("assumptions", []) if a.get("confirmed")]
    broke = [t for t in rt.get("tests", []) if t.get("broke")]
    parts = []
    if confirmed:
        parts.append("Assumptions that broke: " + "; ".join(confirmed))
    if broke:
        parts.append(f"{len(broke)} test(s) broke the earlier version, e.g. input:\n{broke[0]['input'][:300]}")
    return "\n".join(parts)


def loop_depth(code: str) -> int:
    """Deepest nesting of for/while loops, not counting the `while (t--)` test-case loop."""
    depth, best, stack, pending = 0, 0, [], False
    for ln in code.splitlines():
        is_loop = re.search(r"\b(for|while)\s*\(", ln) and not re.search(r"while\s*\(\s*\w+\s*--\s*\)", ln)
        if is_loop:
            depth += 1
            best = max(best, depth)
            if "{" in ln:
                stack.append(True)
            else:
                pending = True  # single-statement body: the loop ends with this or the next line
                if ln.rstrip().endswith(";"):
                    depth -= 1
                    pending = False
            continue
        for ch in ln:
            if ch == "{":
                stack.append(False)
            elif ch == "}" and stack:
                if stack.pop():
                    depth -= 1
        if pending and ln.rstrip().endswith(";"):
            depth -= 1
            pending = False
    return best


def complexity_guess(code: str) -> str:
    logn = re.search(r"sort|map<|set<|lower_bound|upper_bound|priority_queue", code)
    if loop_depth(code) >= 2:
        return "O(n^2) time" + (" (plus a log factor)" if logn else "")
    if logn:
        return "O(n log n) time, O(n) memory"
    return "O(n) time, O(n) memory"


def _offline(p, code, redteam, skills) -> dict:
    lead = p.micro_skills[0] if p.micro_skills else None
    confirmed = [a["description"] for a in (redteam or {}).get("assumptions", []) if a.get("confirmed")]
    broke = [t for t in (redteam or {}).get("tests", []) if t.get("broke")]
    if confirmed:
        mistake = "Earlier version " + confirmed[0][0].lower() + confirmed[0][1:].rstrip(".") + ", and that broke."
    elif broke:
        first = broke[0]["input"].strip().splitlines()
        mistake = f"An earlier version failed on a {len(first)}-line input starting with \"{first[0][:40]}\"."
    else:
        mistake = ""
    return {
        "title": p.title,
        "key_observation": p.meta.get("key_idea") or (skills.get(lead, "").capitalize() + "." if lead else ""),
        "mistake_fixed": mistake,
        "complexity": complexity_guess(code),
        "skills": p.micro_skills,
        "revise_question": p.meta.get("revise_question") or f"Without looking: what is the one observation that makes {p.title} easy?",
    }


def update(handle: str, note_id: str, fields: dict) -> dict:
    with store.edit(handle) as d:
        for n in d["notes"]:
            if n["note_id"] == note_id:
                for k in FIELDS:
                    if k in fields and fields[k] is not None:
                        n[k] = fields[k]
                n["draft"] = False
                n["updated_at"] = time.time()
                _schedule(d, n)
                return n
    raise KeyError(note_id)


def _schedule(d: dict, note: dict):
    """A saved note becomes a revision card, first due tomorrow."""
    item_id = f"rev_{note['note_id']}"
    if item_id not in d["revision"]:
        d["revision"][item_id] = {"item_id": item_id, "type": "note", "ref_id": note["note_id"],
                                  "title": note["title"], "ef": 2.5, "interval": 0, "reps": 0,
                                  "due": time.time() + 86400}


def search(handle: str, skill: str | None, q: str | None) -> list:
    notes = store.load(handle)["notes"]
    if skill:
        notes = [n for n in notes if skill in n.get("skills", [])]
    if q:
        ql = q.lower()
        notes = [n for n in notes if ql in json.dumps({k: n.get(k) for k in FIELDS + ("problem_title",)}).lower()]
    return sorted(notes, key=lambda n: n.get("created_at", 0), reverse=True)
