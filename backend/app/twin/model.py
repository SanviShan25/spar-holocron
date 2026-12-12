"""Solver Twin: one Elo rating per micro-skill, exactly as described in CLAUDE.md.

    E = 1 / (1 + 10^((D - R_s) / 400))
    R_s += K * (outcome - E) / |S|            for every skill s of the problem, K = 32
    R_eff = 0.5 * min(R_s) + 0.5 * mean(R_s)  over the problem's skills
    p_solve = 1 / (1 + 10^((D - R_eff) / 400))

min + mean on purpose: one weak skill sinks a problem even if the rest are easy for you.
"""
import json
from dataclasses import dataclass, field

from ..paths import DATA

START = 1200.0
K = 32
REC_LOW, REC_HIGH = 0.55, 0.70


def taxonomy() -> list[dict]:
    tax = json.loads((DATA / "taxonomy.json").read_text())
    return [{**s, "group": g["name"]} for g in tax["groups"] for s in g["skills"]]


# CF tag -> the micro-skill it most often means, most specific tags first. "math" and
# "implementation" are on almost every problem, so they only count when nothing better is there.
TAG_SKILL = [
    ("dsu", "sk_dsu"),
    ("two pointers", "sk_two_pointers_monotonic"),
    ("binary search", "sk_binary_search_answer"),
    ("bitmasks", "sk_bitmasks"),
    ("number theory", "sk_number_theory"),
    ("combinatorics", "sk_combinatorics"),
    ("hashing", "sk_prefix_hashmap"),
    ("shortest paths", "sk_graph_bfs"),
    ("graphs", "sk_graph_bfs"),
    ("dfs and similar", "sk_graph_bfs"),
    ("trees", "sk_graph_bfs"),
    ("dp", "sk_dp_1d"),
    ("greedy", "sk_greedy_exchange"),
    ("sortings", "sk_sorting_adjacent"),
    ("data structures", "sk_prefix_sums"),
    ("constructive algorithms", "sk_edge_small_n"),
    ("brute force", "sk_simulation"),
    ("strings", "sk_simulation"),
    ("implementation", "sk_simulation"),
    ("math", "sk_number_theory"),
]


def skills_for(problem: dict) -> list[str]:
    """Hand tags if we have them, otherwise the two most specific skills its CF tags point at."""
    if problem.get("micro_skills"):
        return list(problem["micro_skills"])
    tags = set(problem.get("tags", []))
    out = []
    for tag, sid in TAG_SKILL:
        if tag in tags and sid not in out:
            out.append(sid)
    return out[:2]


def expected(d: float, r: float) -> float:
    return 1 / (1 + 10 ** ((d - r) / 400))


@dataclass
class Twin:
    ratings: dict = field(default_factory=dict)
    seen: dict = field(default_factory=dict)  # skill -> number of problems that touched it

    def r(self, skill: str) -> float:
        return self.ratings.get(skill, START)

    def update(self, rating: float, skills: list[str], solved: bool):
        if not skills:
            return
        outcome = 1.0 if solved else 0.0
        # use the ratings from before this problem for every skill, so order inside S doesn't matter
        before = {s: self.r(s) for s in skills}
        for s in skills:
            self.ratings[s] = before[s] + K * (outcome - expected(rating, before[s])) / len(skills)
            self.seen[s] = self.seen.get(s, 0) + 1

    def p_solve(self, rating: float, skills: list[str]) -> float:
        if not skills:
            return expected(rating, START)
        rs = [self.r(s) for s in skills]
        r_eff = 0.5 * min(rs) + 0.5 * sum(rs) / len(rs)
        return expected(rating, r_eff)

    def weakest(self, n: int = 3) -> list[str]:
        # skills we have actually seen evidence for; an untouched skill isn't "weak", it's unknown
        touched = [s for s in self.ratings if self.seen.get(s, 0) >= 2]
        return sorted(touched, key=self.r)[:n]


def build(attempts: list[dict], catalog: dict) -> Twin:
    twin = Twin()
    for a in attempts:
        # seeded demo attempts carry their own rating/skills so they work offline
        p = a if a.get("rating") else catalog.get(a["problem_id"])
        if not p or not p.get("rating"):
            continue
        twin.update(p["rating"], skills_for(p), a["solved"])
    return twin


def recommend(twin: Twin, attempts: list[dict], catalog: dict, n: int = 8) -> list[dict]:
    tried = {a["problem_id"] for a in attempts}
    weak = twin.weakest(5)
    rank = {s: i for i, s in enumerate(weak)}
    picks = []
    for pid, p in catalog.items():
        if pid in tried or not p.get("rating"):
            continue
        skills = skills_for(p)
        if not skills:
            continue
        ps = twin.p_solve(p["rating"], skills)
        if not REC_LOW <= ps <= REC_HIGH:
            continue
        weak_hit = min((rank[s] for s in skills if s in rank), default=99)
        picks.append((weak_hit, abs(ps - 0.625), pid, p, skills, ps))
    picks.sort(key=lambda x: x[:3])
    # at most two per lead skill, otherwise the list is eight copies of the same idea
    out, per_skill = [], {}
    for _, _, pid, p, skills, ps in picks:
        lead = min(skills, key=lambda s: rank.get(s, 99))
        if per_skill.get(lead, 0) >= 2:
            continue
        per_skill[lead] = per_skill.get(lead, 0) + 1
        out.append({"problem_id": pid, "name": p.get("name", pid), "rating": p["rating"],
                    "p_solve": round(ps, 3), "micro_skills": skills})
        if len(out) == n:
            break
    return out
