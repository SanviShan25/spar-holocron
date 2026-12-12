import json

import pytest
from fastapi.testclient import TestClient

from app import llm, mutate, problems
from app.main import app

client = TestClient(app)

# A tiny "maximum of the array" problem, written the way the model would return it.
GOOD = {
    "title": "Tallest Tower",
    "statement": "Given n heights, print the largest.\n\n## Input\nn, then n integers.\n\n## Output\nThe maximum.",
    "constraints": "1 <= n <= 100000, -10^9 <= a_i <= 10^9",
    "skill_targeted": "sk_test",
    "ref_cpp": "#include <bits/stdc++.h>\nint main(){int n;std::cin>>n;long long b=LLONG_MIN,x;while(n--){std::cin>>x;b=std::max(b,x);}std::cout<<b;}",
    "brute_cpp": "```cpp\n#include <bits/stdc++.h>\nint main(){int n;std::cin>>n;std::vector<long long>a(n);for(auto&x:a)std::cin>>x;std::sort(a.begin(),a.end());std::cout<<a.back();}\n```",
    "gen_py": "import random,sys\nr=random.Random(int(sys.argv[1]))\nn=r.randint(1,min(int(sys.argv[2]),100000))\nprint(n)\nprint(*[r.randint(-10**9,10**9) for _ in range(n)])",
    "validator_py": "import sys\nt=list(map(int,sys.stdin.read().split()))\nassert 1<=t[0]<=100000 and len(t)==t[0]+1\nassert all(-10**9<=x<=10**9 for x in t[1:])",
}
# ref starts the max at 0: wrong whenever every height is negative
BAD = {**GOOD, "ref_cpp": GOOD["ref_cpp"].replace("LLONG_MIN", "0")}


@pytest.fixture
def sandbox(monkeypatch, tmp_path):
    monkeypatch.setattr(mutate, "GENERATED", tmp_path / "gen")
    monkeypatch.setattr(problems, "GENERATED", tmp_path / "gen")
    monkeypatch.setattr(mutate, "REJECTED", tmp_path / "rejected")

    def queue(*specs):
        calls = []

        def fake(name, variables, required=(), extra=""):
            calls.append(extra)
            return json.loads(json.dumps(specs[min(len(calls), len(specs)) - 1]))
        monkeypatch.setattr(llm, "call_json", fake)
        return calls
    return queue, tmp_path


def test_verified(sandbox):
    queue, tmp = sandbox
    queue(GOOD)
    r = client.post("/mutate", json={"problem_id": "sum2", "weak_skill": "sk_test", "n_tests": 300}).json()
    assert r["status"] == "verified", r
    assert r["verified"] == {"tests_run": 300, "passed": 300}
    meta = json.loads((tmp / "gen" / r["variant_id"] / "meta.json").read_text())
    assert meta["status"] == "verified" and meta["base_problem"] == "sum2"
    assert not (tmp / "gen" / r["variant_id"] / "brute.cpp").read_text().startswith("```")
    # served like any other problem
    assert client.get(f"/problems/{r['variant_id']}").json()["title"] == "Tallest Tower"


def test_repair_then_verified(sandbox):
    queue, _ = sandbox
    calls = queue(BAD, GOOD)
    r = client.post("/mutate", json={"problem_id": "sum2", "weak_skill": "sk_test", "n_tests": 300}).json()
    assert r["status"] == "verified"
    assert len(calls) == 2 and "mismatch" in calls[1]


def test_rejected_when_repair_fails(sandbox):
    queue, tmp = sandbox
    queue(BAD, BAD)
    r = client.post("/mutate", json={"problem_id": "sum2", "weak_skill": "sk_test", "n_tests": 300}).json()
    assert r["status"] == "rejected" and "mismatch" in r["reason"]
    assert not (tmp / "gen" / r["variant_id"]).exists()
    assert (tmp / "rejected" / r["variant_id"] / "reason.txt").exists()


def test_lazy_generator_is_rejected(sandbox):
    queue, _ = sandbox
    lazy = {**GOOD, "gen_py": "print(3)\nprint(1, 2, 3)"}
    queue(lazy, lazy)
    r = client.post("/mutate", json={"problem_id": "sum2", "weak_skill": "sk_test", "n_tests": 200}).json()
    assert r["status"] == "rejected" and "barely random" in r["reason"]


def test_skill_description(monkeypatch, tmp_path):
    monkeypatch.setattr(mutate, "DATA", tmp_path)
    assert mutate.skill_description("sk_two_pointers_monotonic") == "two pointers monotonic"
    (tmp_path / "taxonomy.json").write_text(json.dumps(
        {"categories": [{"id": "greedy", "skills": [{"id": "sk_x", "name": "X", "description": "exchange argument"}]}]}))
    assert mutate.skill_description("sk_x") == "exchange argument"
