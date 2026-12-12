from fastapi.testclient import TestClient

from app.main import app
from app.twin import model

client = TestClient(app)


def test_elo_update_matches_formula():
    t = model.Twin()
    t.update(1200, ["a", "b"], True)
    # E = 0.5 at equal ratings, K * (1 - 0.5) / 2 = 8
    assert t.r("a") == 1208 and t.r("b") == 1208
    t.update(1600, ["a"], False)
    assert t.r("a") < 1208


def test_p_solve_uses_min_and_mean():
    t = model.Twin(ratings={"a": 1000, "b": 1400})
    # R_eff = 0.5*1000 + 0.5*1200 = 1100
    assert abs(t.p_solve(1100, ["a", "b"]) - 0.5) < 1e-9


def test_skills_from_tags():
    assert model.skills_for({"tags": ["math", "greedy", "dsu"]}) == ["sk_dsu", "sk_greedy_exchange"]
    assert model.skills_for({"micro_skills": ["sk_x"], "tags": ["dp"]}) == ["sk_x"]


def test_seeded_handle_works_offline():
    body = client.get("/twin/spar_demo").json()
    assert body["source"] == "seeded" and len(body["weakest"]) == 3
    assert all(0.55 <= r["p_solve"] <= 0.70 for r in body["recommended"])
    p = client.get("/twin/spar_demo/predict/stamps").json()
    assert 0 < p["p_solve"] < 1


def test_bad_handle():
    assert client.get("/twin/not a handle").status_code == 400
