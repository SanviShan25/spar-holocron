from app.forensics.analysis import bucket_of, forensics

CONTESTS = [
    {"id": 1, "name": "Round 1", "durationSeconds": 7200, "startTimeSeconds": 1000},
    {"id": 2, "name": "Marathon", "durationSeconds": 7 * 86400, "startTimeSeconds": 2000},
]


def sub(cid, idx, rating, verdict, t, ptype="CONTESTANT", sid=0):
    return {
        "id": sid or t, "contestId": cid, "verdict": verdict, "relativeTimeSeconds": t,
        "creationTimeSeconds": 1000 + t, "author": {"participantType": ptype},
        "problem": {"contestId": cid, "index": idx, "name": idx, "rating": rating},
    }


SUBS = [
    sub(1, "A", 800, "WRONG_ANSWER", 300),
    sub(1, "A", 800, "OK", 600),
    sub(1, "B", 1300, "OK", 1200),
    sub(1, "C", 1700, "COMPILATION_ERROR", 5000),   # ignored
    sub(1, "C", 1700, "WRONG_ANSWER", 6000),        # last 25% (>= 5400)
    sub(1, "C", 1700, "TIME_LIMIT_EXCEEDED", 6500), # last 25%
    sub(1, "D", 2100, "OK", 100, ptype="PRACTICE"), # not a contestant: ignored
    sub(2, "A", 800, "OK", 500000),                 # marathon contest: ignored
]


def test_buckets():
    assert bucket_of(800) == "800-1100" and bucket_of(1500) == "1200-1500"
    assert bucket_of(2400) == "2000+" and bucket_of(None) is None


def test_per_contest():
    out = forensics("x", SUBS, CONTESTS)
    assert out["summary"]["contests"] == 1
    c = out["contests"][0]
    assert c["solve_order"] == ["A", "B"]
    assert c["abandoned"] == ["C"]
    a = next(p for p in c["problems"] if p["index"] == "A")
    assert a["wrong_before_ac"] == 1 and a["time_to_ac_s"] == 600
    assert c["attempts"] == 5 and c["wrong_attempts"] == 3


def test_buckets_and_pressure():
    out = forensics("x", SUBS, CONTESTS)
    b = {r["bucket"]: r for r in out["by_bucket"]}
    assert b["800-1100"]["success_rate"] == 1.0 and b["800-1100"]["wa_rate"] == 0.5
    assert b["1600-1900"]["success_rate"] == 0.0
    tp = out["time_pressure"]
    assert tp["late"] == {"attempts": 2, "wrong": 2, "wa_rate": 1.0}
    assert tp["early"] == {"attempts": 3, "wrong": 1, "wa_rate": 0.333}


def test_no_contests():
    out = forensics("x", [], CONTESTS)
    assert out["summary"]["contests"] == 0 and out["evidence"] == []
