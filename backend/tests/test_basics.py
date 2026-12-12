from fastapi.testclient import TestClient

from app import runner
from app.main import app
from app.paths import DEMO_PROBLEMS
from app.stress import stress

client = TestClient(app)
SUM2 = DEMO_PROBLEMS / "sum2"

HELLO = '#include <bits/stdc++.h>\nint main(){long long a,b;std::cin>>a>>b;std::cout<<a+b;}'


def test_health():
    assert client.get("/health").json() == {"ok": True}


def test_problems():
    ids = [p["id"] for p in client.get("/problems").json()]
    assert "sum2" in ids
    p = client.get("/problems/sum2").json()
    assert p["title"] and "Constraints" in p["statement"]
    assert client.get("/problems/nope").status_code == 404
    assert client.get("/problems/..%2F..%2Fetc").status_code == 404


def test_run_ok():
    r = client.post("/run", json={"code": HELLO, "input": "2 3"}).json()
    assert r["verdict"] == "OK" and r["stdout"].strip() == "5"


def test_run_ce():
    r = client.post("/run", json={"code": "int main(){ return x; }", "input": ""}).json()
    assert r["verdict"] == "CE" and "error" in r and "/tmp" not in r["error"]


def test_run_tle_and_re():
    tle = runner.run_cpp("int main(){ volatile long x=0; while(1) x++; }", "", 0.3)
    assert tle.verdict == "TLE"
    re_ = runner.run_cpp("int main(){ int *p = nullptr; return *p; }", "")
    assert re_.verdict == "RE"
    nonzero = runner.run_cpp("int main(){ return 3; }", "")
    assert nonzero.verdict == "RE" and "3" in nonzero.stderr


def test_output_cap():
    r = runner.run_cpp('#include <cstdio>\nint main(){ while(1) puts("spam spam spam"); }', "", 2)
    assert r.verdict == "RE" and r.truncated and len(r.stdout) <= runner.OUTPUT_CAP


def test_compare():
    assert runner.compare("1 2\n3\n", "1 2 3")
    assert not runner.compare("1 2", "1 2 3")


def test_stress_finds_overflow_and_shrinks():
    res = stress(SUM2, (SUM2 / "buggy_overflow.cpp").read_text(), n_tests=200, max_n=16)
    f = res["failure"]
    assert f and f["broke"]
    n = int(f["input"].split()[0])
    assert n <= 4, f"shrink should get close to n=3, got n={n}"


def test_stress_passes_ref():
    res = stress(SUM2, (SUM2 / "ref.cpp").read_text(), n_tests=100, max_n=16)
    assert res["failure"] is None and res["tests_run"] == 100
