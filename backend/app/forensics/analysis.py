"""Contest forensics: pure computation over Codeforces submissions (no LLM, no network).

Only real contest participations count: author.participantType == "CONTESTANT"
(no virtual, practice or out-of-competition runs).

Terms used in the output:
* attempt     a judged submission. Compilation errors, skipped, partial-score and
              still-testing submissions are ignored. Contests longer than 5 hours are skipped.
* wrong       an attempt with any verdict other than OK (WA, TLE, RE, MLE, hacked, ...).
* wa_rate     wrong attempts / all attempts.
* abandoned   a problem attempted in a contest but never accepted in it.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

# PARTIAL is subtask credit in IOI-style rounds, not a wrong answer.
IGNORED_VERDICTS = {"COMPILATION_ERROR", "SKIPPED", "TESTING", "PARTIAL", None}
MAX_CONTEST_S = 5 * 60 * 60   # skip week-long "practice"/marathon contests: their timings mean nothing
BUCKETS = [
    ("800-1100", 800, 1100),
    ("1200-1500", 1200, 1500),
    ("1600-1900", 1600, 1900),
    ("2000+", 2000, 10_000),
]
PRESSURE_FRACTION = 0.75   # the last 25% of contest time counts as "under pressure"
TREND_CONTESTS = 10


def bucket_of(rating: int | None) -> str | None:
    if rating is None:
        return None
    for name, lo, hi in BUCKETS:
        if lo <= rating <= hi:
            return name
    return None


def _rate(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{round(x * 100)}%"


def _contest_submissions(submissions: list[dict], meta: dict[int, dict]) -> dict[int, list[dict]]:
    by_contest: dict[int, list[dict]] = defaultdict(list)
    for s in submissions:
        author = s.get("author") or {}
        if author.get("participantType") != "CONTESTANT":
            continue
        if s.get("verdict") in IGNORED_VERDICTS:
            continue
        cid = s.get("contestId") or (s.get("problem") or {}).get("contestId")
        if cid is None:
            continue
        duration = (meta.get(int(cid)) or {}).get("durationSeconds")
        if duration and duration > MAX_CONTEST_S:
            continue
        by_contest[int(cid)].append(s)
    return by_contest


def analyze_contest(contest: dict, subs: list[dict]) -> dict:
    """Per-contest breakdown: solve order, time to AC, wrong attempts, abandoned problems."""
    duration = int(contest.get("durationSeconds") or 0)
    by_problem: dict[str, list[dict]] = defaultdict(list)
    for s in subs:
        by_problem[s["problem"]["index"]].append(s)

    problems = []
    for index, plist in by_problem.items():
        plist.sort(key=lambda s: (s.get("relativeTimeSeconds", 0), s.get("id", 0)))
        p = plist[0]["problem"]
        wrong_before = 0
        ac_time = None
        for s in plist:
            if s["verdict"] == "OK":
                ac_time = int(s.get("relativeTimeSeconds", 0))
                break
            wrong_before += 1
        first_try = int(plist[0].get("relativeTimeSeconds", 0))
        problems.append({
            "index": index,
            "name": p.get("name"),
            "rating": p.get("rating"),
            "bucket": bucket_of(p.get("rating")),
            "solved": ac_time is not None,
            "time_to_ac_s": ac_time,
            "time_to_ac_min": None if ac_time is None else round(ac_time / 60, 1),
            "wrong_before_ac": wrong_before if ac_time is not None else None,
            "wrong_attempts": sum(1 for s in plist if s["verdict"] != "OK"),
            "first_attempt_min": round(first_try / 60, 1),
            "attempts": len(plist),
        })

    solved = sorted((p for p in problems if p["solved"]), key=lambda p: p["time_to_ac_s"])
    for rank, p in enumerate(solved, 1):
        p["solve_rank"] = rank
    problems.sort(key=lambda p: p["index"])

    attempts = len(subs)
    wrong = sum(1 for s in subs if s["verdict"] != "OK")
    start = contest.get("startTimeSeconds") or min(s.get("creationTimeSeconds", 0) for s in subs)
    return {
        "contest_id": contest["id"],
        "name": contest.get("name", f"Contest {contest['id']}"),
        "start_time": start,
        "duration_s": duration,
        "solve_order": [p["index"] for p in solved],
        "solved": len(solved),
        "attempted": len(problems),
        "abandoned": [p["index"] for p in problems if not p["solved"]],
        "attempts": attempts,
        "wrong_attempts": wrong,
        "wa_rate": _rate(wrong, attempts),
        "avg_time_to_ac_min": round(sum(p["time_to_ac_s"] for p in solved) / len(solved) / 60, 1) if solved else None,
        "problems": problems,
    }


def _by_bucket(contests: list[dict]) -> list[dict]:
    rows = []
    for name, _, _ in BUCKETS:
        probs = [p for c in contests for p in c["problems"] if p["bucket"] == name]
        attempts = sum(p["attempts"] for p in probs)
        wrong = sum(p["wrong_attempts"] for p in probs)
        solved = sum(1 for p in probs if p["solved"])
        rows.append({
            "bucket": name,
            "problems_attempted": len(probs),
            "problems_solved": solved,
            "success_rate": _rate(solved, len(probs)),
            "attempts": attempts,
            "wrong_attempts": wrong,
            "wa_rate": _rate(wrong, attempts),
        })
    return rows


def _time_pressure(by_contest: dict[int, list[dict]], meta: dict[int, dict]) -> dict:
    early = {"attempts": 0, "wrong": 0}
    late = {"attempts": 0, "wrong": 0}
    for cid, subs in by_contest.items():
        duration = (meta.get(cid) or {}).get("durationSeconds")
        if not duration:
            continue
        cutoff = duration * PRESSURE_FRACTION
        for s in subs:
            t = s.get("relativeTimeSeconds")
            if t is None or t > duration:          # late submissions after the end are not "in contest"
                continue
            side = late if t >= cutoff else early
            side["attempts"] += 1
            side["wrong"] += s["verdict"] != "OK"
    total_wrong = early["wrong"] + late["wrong"]
    return {
        "cutoff_fraction": PRESSURE_FRACTION,
        "early": {**early, "wa_rate": _rate(early["wrong"], early["attempts"])},
        "late": {**late, "wa_rate": _rate(late["wrong"], late["attempts"])},
        "late_share_of_wrong": _rate(late["wrong"], total_wrong),
        "late_share_of_attempts": _rate(late["attempts"], early["attempts"] + late["attempts"]),
    }


def _trend(contests: list[dict]) -> dict:
    recent = sorted(contests, key=lambda c: c["start_time"])[-TREND_CONTESTS:]
    points = [{
        "contest_id": c["contest_id"],
        "name": c["name"],
        "start_time": c["start_time"],
        "solved": c["solved"],
        "attempted": c["attempted"],
        "abandoned": len(c["abandoned"]),
        "wa_rate": c["wa_rate"],
        "avg_time_to_ac_min": c["avg_time_to_ac_min"],
    } for c in recent]

    def avg(rows: list[dict], key: str) -> float | None:
        vals = [r[key] for r in rows if r[key] is not None]
        return round(sum(vals) / len(vals), 3) if vals else None

    half = len(points) // 2
    first, second = points[:half], points[half:]
    return {
        "contests": points,
        "first_half": {"solved": avg(first, "solved"), "wa_rate": avg(first, "wa_rate")},
        "second_half": {"solved": avg(second, "solved"), "wa_rate": avg(second, "wa_rate")},
    }


def _evidence(contests: list[dict], buckets: list[dict], pressure: dict, trend: dict) -> list[dict]:
    """Plain-English findings, strongest first. Each carries the numbers it is based on."""
    out: list[dict] = []

    # 1. Time pressure
    late, early = pressure["late"], pressure["early"]
    if late["attempts"] >= 3 and early["attempts"] >= 3 and late["wa_rate"] is not None and early["wa_rate"] is not None:
        diff = late["wa_rate"] - early["wa_rate"]
        if abs(diff) >= 0.08:
            word = "more" if diff > 0 else "less"
            text = (f"Your submissions in the last 25% of a contest are wrong {_pct(late['wa_rate'])} of the time, "
                    f"vs {_pct(early['wa_rate'])} earlier: you get {word} error-prone under time pressure.")
        else:
            text = (f"Time pressure barely changes your accuracy: {_pct(late['wa_rate'])} of late submissions are wrong "
                    f"vs {_pct(early['wa_rate'])} earlier.")
        out.append({"id": "time_pressure", "text": text, "weight": abs(diff) + 0.05,
                    "numbers": {"late_wa_rate": late["wa_rate"], "early_wa_rate": early["wa_rate"],
                                "late_attempts": late["attempts"], "early_attempts": early["attempts"]}})
    if pressure["late_share_of_wrong"] is not None and early["wrong"] + late["wrong"] >= 5:
        share = pressure["late_share_of_wrong"]
        out.append({"id": "late_wrong_share",
                    "text": (f"{_pct(share)} of your wrong submissions happen in the last 25% of contest time "
                             f"(the other {100 - round(share * 100)}% come before), though only "
                             f"{_pct(pressure['late_share_of_attempts'])} of all your submissions are that late."),
                    "weight": max(0.0, share - (pressure["late_share_of_attempts"] or 0)),
                    "numbers": {"late_share_of_wrong": share,
                                "late_share_of_attempts": pressure["late_share_of_attempts"]}})

    # 2. Rating wall: biggest drop in success rate between neighbouring buckets
    rated = [b for b in buckets if b["problems_attempted"] >= 3 and b["success_rate"] is not None]
    best = None
    for a, b in zip(rated, rated[1:]):
        drop = a["success_rate"] - b["success_rate"]
        if best is None or drop > best[0]:
            best = (drop, a, b)
    if best and best[0] >= 0.15:
        drop, a, b = best
        out.append({"id": "rating_wall",
                    "text": (f"Your contest success rate falls from {_pct(a['success_rate'])} on {a['bucket']} problems "
                             f"to {_pct(b['success_rate'])} on {b['bucket']} "
                             f"({b['problems_solved']}/{b['problems_attempted']} solved): that is your current wall."),
                    "weight": drop,
                    "numbers": {"from_bucket": a["bucket"], "from_rate": a["success_rate"],
                                "to_bucket": b["bucket"], "to_rate": b["success_rate"]}})

    # 3. Wrong-answer rate by bucket (worst bucket with enough data)
    wa_rows = [b for b in buckets if b["attempts"] >= 5 and b["wa_rate"] is not None]
    if wa_rows:
        worst = max(wa_rows, key=lambda b: b["wa_rate"])
        out.append({"id": "wa_by_bucket",
                    "text": (f"On {worst['bucket']} problems, {_pct(worst['wa_rate'])} of your submissions are rejected "
                             f"({worst['wrong_attempts']} of {worst['attempts']}), your worst rating band."),
                    "weight": worst["wa_rate"] * 0.6,
                    "numbers": {"bucket": worst["bucket"], "wa_rate": worst["wa_rate"],
                                "wrong": worst["wrong_attempts"], "attempts": worst["attempts"]}})

    # 4. Abandonment
    attempted = sum(c["attempted"] for c in contests)
    abandoned = sum(len(c["abandoned"]) for c in contests)
    if attempted >= 5 and abandoned:
        aband_wrong = [p["wrong_attempts"] for c in contests for p in c["problems"] if not p["solved"]]
        avg_w = sum(aband_wrong) / len(aband_wrong)
        out.append({"id": "abandonment",
                    "text": (f"You abandoned {abandoned} of {attempted} problems you attempted in contests "
                             f"({_pct(abandoned / attempted)}), after {avg_w:.1f} wrong tries on average."),
                    "weight": abandoned / attempted,
                    "numbers": {"abandoned": abandoned, "attempted": attempted,
                                "avg_wrong_before_abandon": round(avg_w, 2)}})

    # 5. First-try accuracy on solved problems
    solved = [p for c in contests for p in c["problems"] if p["solved"]]
    if len(solved) >= 5:
        first_try = sum(1 for p in solved if p["wrong_before_ac"] == 0)
        avg_wb = sum(p["wrong_before_ac"] for p in solved) / len(solved)
        out.append({"id": "first_try",
                    "text": (f"{_pct(first_try / len(solved))} of your contest ACs are first-try "
                             f"({first_try}/{len(solved)}); on average you need {avg_wb:.1f} wrong attempts before AC."),
                    "weight": 0.3 * (1 - first_try / len(solved)) + 0.05,
                    "numbers": {"first_try": first_try, "solved": len(solved), "avg_wrong_before_ac": round(avg_wb, 2)}})

    # 6. Trend over the last contests
    f, s = trend["first_half"], trend["second_half"]
    n = len(trend["contests"])
    if n >= 4 and f["solved"] is not None and s["solved"] is not None:
        d_solved = s["solved"] - f["solved"]
        wa_part = ""
        if f["wa_rate"] is not None and s["wa_rate"] is not None:
            wa_part = f", and your wrong-submission rate went from {_pct(f['wa_rate'])} to {_pct(s['wa_rate'])}"
        direction = "up" if d_solved > 0.2 else "down" if d_solved < -0.2 else "flat"
        out.append({"id": "trend",
                    "text": (f"Over your last {n} contests, problems solved per contest went {direction} "
                             f"from {f['solved']:.1f} to {s['solved']:.1f} (older half vs newer half){wa_part}."),
                    "weight": abs(d_solved) / 2 + 0.05,
                    "numbers": {"contests": n, "solved_before": f["solved"], "solved_after": s["solved"],
                                "wa_rate_before": f["wa_rate"], "wa_rate_after": s["wa_rate"]}})

    # 7. Speed: how long the first solve takes
    if sum(1 for c in contests if c["solve_order"]) >= 3:
        first_times = []
        for c in contests:
            if c["solve_order"]:
                p = next(p for p in c["problems"] if p["index"] == c["solve_order"][0])
                first_times.append(p["time_to_ac_min"])
        first_times.sort()
        median = first_times[len(first_times) // 2]
        out.append({"id": "first_solve_speed",
                    "text": f"Your first AC in a contest comes after {median:.0f} minutes (median over {len(first_times)} contests).",
                    "weight": 0.1,
                    "numbers": {"median_first_ac_min": median, "contests": len(first_times)}})

    out.sort(key=lambda e: e["weight"], reverse=True)
    for e in out:
        e.pop("weight")
    return out[:6]


def forensics(handle: str, submissions: list[dict], contest_list: list[dict]) -> dict[str, Any]:
    meta = {int(c["id"]): c for c in contest_list}
    by_contest = _contest_submissions(submissions, meta)
    contests = []
    for cid, subs in by_contest.items():
        contest = meta.get(cid) or {"id": cid}
        contests.append(analyze_contest(contest, subs))
    contests.sort(key=lambda c: c["start_time"], reverse=True)

    buckets = _by_bucket(contests)
    pressure = _time_pressure(by_contest, meta)
    trend = _trend(contests)
    attempted = sum(c["attempted"] for c in contests)
    solved = sum(c["solved"] for c in contests)
    attempts = sum(c["attempts"] for c in contests)
    wrong = sum(c["wrong_attempts"] for c in contests)

    return {
        "handle": handle,
        "summary": {
            "contests": len(contests),
            "problems_attempted": attempted,
            "problems_solved": solved,
            "success_rate": _rate(solved, attempted),
            "attempts": attempts,
            "wrong_attempts": wrong,
            "wa_rate": _rate(wrong, attempts),
            "abandoned": sum(len(c["abandoned"]) for c in contests),
        },
        "by_bucket": buckets,
        "time_pressure": pressure,
        "trend": trend,
        "evidence": _evidence(contests, buckets, pressure, trend) if contests else [],
        "contests": contests,
        "definitions": {
            "wrong": "any judged verdict other than OK; compilation errors, skipped and partial-score submissions are ignored",
            "contests": "real participations only (participantType CONTESTANT), contests up to 5 hours long",
            "time_pressure": "submissions in the last 25% of the contest's duration",
            "abandoned": "attempted in the contest but never accepted during it",
        },
    }
