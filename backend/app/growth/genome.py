"""Bug Genome: what kind of mistakes does this person keep making?

record()   wrong attempt + accepted code -> one category from the fixed list in CLAUDE.md
precheck() a personal lint: looks at new code for the patterns this user has been bitten by
           before, and asks about them. It never says what to change.

The LLM does the classification when it's available. The regex fallback below is crude but it
gets the common demo cases right (int -> long long, a memset added inside the test loop, ...).
"""
import difflib
import re
import time
from collections import Counter

from .. import llm, usercode
from .notes import loop_depth

CATEGORIES = ["boundary", "overflow", "reset_multitest", "off_by_one", "wrong_greedy",
              "complexity", "uninitialized", "io_format", "other"]

LABELS = {
    "boundary": "Boundary cases",
    "overflow": "Integer overflow",
    "reset_multitest": "State leaking between tests",
    "off_by_one": "Off by one",
    "wrong_greedy": "Unproven greedy",
    "complexity": "Too slow",
    "uninitialized": "Uninitialised values",
    "io_format": "I/O and format",
    "other": "Other",
}


# ---- classification ------------------------------------------------------------------------

def classify(wrong_code: str, ac_code: str) -> dict:
    wrong, ac = usercode.clean(wrong_code), usercode.clean(ac_code)
    diff = "\n".join(difflib.unified_diff(wrong.splitlines(), ac.splitlines(), "wrong", "accepted", lineterm="", n=1))
    try:
        data = llm.call_json("genome", {"wrong_code": llm.number_lines(wrong), "ac_code": ac, "diff": diff},
                             required=("category", "description"))
        cat = str(data.get("category", "")).strip().lower()
        if cat in CATEGORIES:
            line = data.get("line")
            return {"category": cat, "description": str(data["description"]).strip(),
                    "line": line if isinstance(line, int) else _first_changed_line(wrong, ac)}
    except llm.LLMError:
        pass
    return _classify_offline(wrong, ac)


def _first_changed_line(wrong: str, ac: str) -> int | None:
    sm = difflib.SequenceMatcher(a=wrong.splitlines(), b=ac.splitlines())
    for tag, i1, _, _, _ in sm.get_opcodes():
        if tag != "equal":
            return i1 + 1
    return None


def _classify_offline(wrong: str, ac: str) -> dict:
    wl, al = wrong.splitlines(), ac.splitlines()
    sm = difflib.SequenceMatcher(a=wl, b=al)
    removed, added, first = [], [], None
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        first = first or i1 + 1
        removed += wl[i1:i2]
        added += al[j1:j2]
    rem, add = "\n".join(removed), "\n".join(added)

    def has(pat, text):
        return re.search(pat, text) is not None

    multitest = has(r"while\s*\(\s*\w+\s*--\s*\)|for\s*\(.*\btc\b", wrong)
    rules = [
        ("complexity", has(r"\b(count|find)\s*\(", rem) and not has(r"\b(count|find)\s*\(", add)
         or loop_depth(wrong) > loop_depth(ac),
         "The approach did too much work for the largest n."),
        ("overflow", has(r"long\s+long|int64_t|__int128|\bll\b", add) and not has(r"long\s+long|\bll\b", rem),
         "A value outgrew a 32-bit int; the accepted version uses a wider type."),
        ("reset_multitest", multitest and has(r"memset|fill\s*\(|\.clear\(\)|=\s*0\s*;|assign\(", add),
         "State from one test case leaked into the next."),
        ("boundary", has(r"n\s*(==|<=)\s*[01]\b|n\s*<\s*2\b|\.empty\(\)|size\(\)\s*(==|<)\s*[12]", add),
         "A tiny input (n = 1 or an empty range) wasn't handled."),
        ("wrong_greedy", has(r"sort|rbegin|greater", rem) and has(r"dp|best\[|memo", add),
         "A greedy choice that looked right had a counterexample."),
        ("off_by_one", has(r"<=|<|\+\s*1|-\s*1", rem) and has(r"<=|<|\+\s*1|-\s*1", add) and len(removed) <= 2,
         "A loop bound or index was off by one."),
        ("io_format", has(r"setprecision|printf|endl|\"\\n\"|YES|NO|Yes|No", add + rem) and len(removed) <= 3,
         "The answer was right but printed in the wrong format."),
        ("uninitialized", has(r"\b(int|long long)\s+\w+\s*;", rem) and has(r"=\s*0", add),
         "A variable was used before it was given a value."),
    ]
    for cat, hit, desc in rules:
        if hit:
            return {"category": cat, "description": desc, "line": first}
    return {"category": "other", "description": "The accepted version changes the logic in a way that doesn't fit one bucket.",
            "line": first}


def record(data: dict, problem_id: str, wrong_code: str, ac_code: str) -> dict:
    result = classify(wrong_code, ac_code)
    data["genome"].append({**result, "problem_id": problem_id, "created_at": time.time()})
    return result


def summary(data: dict) -> dict:
    counts = Counter(g["category"] for g in data["genome"])
    cats = {c: counts.get(c, 0) for c in CATEGORIES}
    recent = sorted(data["genome"], key=lambda g: g.get("created_at", 0), reverse=True)[:8]
    top = max(cats, key=cats.get) if any(cats.values()) else None
    warning = None
    if top:
        warning = f"{LABELS[top]} is your most common bug ({cats[top]} of {sum(cats.values())}). " \
                  f"SPAR will flag it in new code before you submit."
    return {"categories": cats, "labels": LABELS, "recent": recent, "top_warning": warning}


# ---- personal lint -------------------------------------------------------------------------
# Every rule returns (line, message). Messages are questions on purpose: we point, we don't fix.

def _lines(code):
    return code.splitlines()


def _rule_overflow(code):
    out = []
    lines = _lines(code)
    for i, ln in enumerate(lines, 1):
        m = re.search(r"\bint\s+(\w+)\s*=\s*0\s*[;,]", ln)
        if not m:
            continue
        var = m.group(1)
        rest = "\n".join(lines[i:])
        # += of a literal or a comparison is a counter bounded by n; += of a value or *= can blow up
        grows = re.search(rf"\b{var}\s*\*=", rest) or any(
            not re.fullmatch(r"\s*(\d+|\(?.*(==|!=|<|>).*\)?|.*/.*|alone|ok|found|good)\s*", rhs)
            for rhs in re.findall(rf"\b{var}\s*\+=\s*([^;]+);", rest))
        if grows:
            out.append((i, f"`{var}` is an int that keeps growing. What is the largest value it can reach?"))
    return out


def _rule_reset(code):
    if not re.search(r"while\s*\(\s*\w+\s*--\s*\)|for\s*\(\s*int\s+\w+\s*=\s*\d\s*;\s*\w+\s*<=?\s*t\b", code):
        return []
    main_at = code.find("main(")
    globals_ = re.findall(r"^\s*(?:int|long long|bool|ll|vector<[^>]+>|map<[^>]+>|set<[^>]+>)\s+(\w+)(?:\[|\s*;|\s*\()",
                          code[:main_at], re.M) if main_at > 0 else []
    out = []
    for g in globals_:
        if not re.search(rf"memset\s*\(\s*{g}|fill\s*\(\s*{g}|{g}\s*\.\s*(clear|assign)|{g}\s*\[[^\]]*\]\s*=\s*0", code):
            line = next((i for i, ln in enumerate(_lines(code), 1) if re.search(rf"\b{g}\b", ln)), None)
            out.append((line, f"`{g}` lives outside the test loop. What is still inside it when the second test starts?"))
    return out


def _rule_boundary(code):
    if re.search(r"n\s*(==|<=)\s*1|n\s*<\s*2|\.empty\(\)", code):
        return []
    for i, ln in enumerate(_lines(code), 1):
        # a "best so far" that starts at infinity gets printed as-is when the loop never runs
        if re.search(r"=\s*(INT_MAX|LLONG_MAX|1e18|2e18|1e9|INF)\b", ln) and "const" not in ln:
            return [(i, "If the loop below never runs (say n = 1), what gets printed?")]
        if re.search(r"\w\[\s*1\s*\]|\[\s*n\s*-\s*2\s*\]", ln):
            return [(i, "What does your program print when n = 1?")]
    return []


def _rule_complexity(code):
    lines = _lines(code)
    out = []
    for i, ln in enumerate(lines, 1):
        if re.search(r"\b(count|find)\s*\(\s*\w+\.begin\(\)", ln) and any(
                re.search(r"\bfor\s*\(", lines[j]) for j in range(max(0, i - 4), i)):
            out.append((i, "This scans the whole array inside a loop. How many operations is that for the biggest n?"))
    loops = [i for i, ln in enumerate(lines, 1) if re.search(r"for\s*\(.*<\s*n\b", ln)]
    for a, b in zip(loops, loops[1:]):
        if b - a <= 2:
            out.append((a, "Two nested loops up to n. Is n squared fast enough for the constraints?"))
            break
    return out


def _rule_uninitialized(code):
    out = []
    lines = _lines(code)
    for i, ln in enumerate(lines, 1):
        for var in re.findall(r"^\s+(?:int|long long)\s+(\w+)\s*;", ln):
            rest = "\n".join(lines[i:])
            first_use = re.search(rf"\b{var}\b\s*(\+=|-=|\*=|=|>>|\))", rest)
            if first_use and first_use.group(1) in ("+=", "-=", "*="):
                out.append((i, f"`{var}` is declared without a value and then updated. What does it start at?"))
    return out


def _rule_off_by_one(code):
    if not re.search(r"vector<[^>]+>\s+\w+\s*\(\s*n\s*\)", code):
        return []
    for i, ln in enumerate(_lines(code), 1):
        if re.search(r"for\s*\(\s*int\s+\w+\s*=\s*0\s*;\s*\w+\s*<=\s*n\s*;", ln):
            return [(i, "The vector has n elements and this loop runs n + 1 times. Which index does the last pass touch?")]
    return []


def _rule_greedy(code):
    for i, ln in enumerate(_lines(code), 1):
        if re.search(r"sort\s*\(.*(rbegin|greater)", ln):
            return [(i, "Biggest-first greedy. Can you find a tiny input where taking the biggest first is not optimal?")]
    return []


def _rule_io(code):
    lines = _lines(code)
    in_loop = any(re.search(r"while\s*\(\s*\w+\s*--", ln) for ln in lines)
    if in_loop and "endl" in code and "sync_with_stdio" not in code:
        i = next(i for i, ln in enumerate(lines, 1) if "endl" in ln)
        return [(i, "endl flushes every line. With 10^4 test cases, how much time does that cost?")]
    return []


RULES = {
    "overflow": _rule_overflow,
    "reset_multitest": _rule_reset,
    "boundary": _rule_boundary,
    "complexity": _rule_complexity,
    "uninitialized": _rule_uninitialized,
    "off_by_one": _rule_off_by_one,
    "wrong_greedy": _rule_greedy,
    "io_format": _rule_io,
}


def precheck(data: dict, code: str) -> dict:
    code = usercode.clean(code)
    counts = Counter(g["category"] for g in data["genome"])
    warnings = []
    for cat, rule in RULES.items():
        for line, msg in rule(code)[:3]:
            n = counts.get(cat, 0)
            if n:
                msg += f" (You've been caught by {LABELS[cat].lower()} {n} time{'s' if n > 1 else ''}.)"
            warnings.append({"category": cat, "message": msg, "line": line, "history": n})
    # the bugs this person actually makes go first
    warnings.sort(key=lambda w: (-w["history"], w["line"] or 0))
    return {"warnings": warnings}
