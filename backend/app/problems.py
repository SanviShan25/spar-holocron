"""Loading problems from disk. A problem is just a folder (see "Problem folder contract" in CLAUDE.md).

Hand-made demo problems live in demo/problems, Mutator output in demo/generated. Both use the
same layout, so everything downstream can treat them the same way.
"""
import json
import re
from dataclasses import dataclass
from pathlib import Path

from .paths import DEMO_PROBLEMS, GENERATED

_ID_RE = re.compile(r"^[A-Za-z0-9_\-]+$")


class ProblemNotFound(Exception):
    pass


@dataclass
class Problem:
    id: str
    dir: Path
    meta: dict
    statement: str

    @property
    def title(self) -> str:
        return self.meta.get("title", self.id)

    @property
    def rating(self):
        return self.meta.get("rating")

    @property
    def micro_skills(self) -> list:
        return self.meta.get("micro_skills", [])

    @property
    def time_limit_ms(self) -> int:
        return int(self.meta.get("time_limit_ms", 2000))

    @property
    def constraints(self) -> str:
        return extract_constraints(self.statement)

    def file(self, name: str) -> Path:
        return self.dir / name

    def summary(self) -> dict:
        return {"id": self.id, "title": self.title, "rating": self.rating, "micro_skills": self.micro_skills}

    def full(self) -> dict:
        return {**self.summary(), "statement": self.statement}


def find_dir(problem_id: str) -> Path:
    # problem_id goes straight into a path, so be strict about what it can contain
    if not _ID_RE.match(problem_id or ""):
        raise ProblemNotFound(problem_id)
    for base in (DEMO_PROBLEMS, GENERATED):
        d = base / problem_id
        if (d / "meta.json").is_file():
            return d
    raise ProblemNotFound(problem_id)


def load(problem_id: str) -> Problem:
    d = find_dir(problem_id)
    meta = json.loads((d / "meta.json").read_text())
    stmt_path = d / "statement.md"
    statement = stmt_path.read_text() if stmt_path.exists() else ""
    return Problem(id=meta.get("id", problem_id), dir=d, meta=meta, statement=statement)


def list_all(include_generated: bool = False) -> list[Problem]:
    bases = [DEMO_PROBLEMS] + ([GENERATED] if include_generated else [])
    out = []
    for base in bases:
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            if (d / "meta.json").is_file():
                try:
                    out.append(load(d.name))
                except (ValueError, OSError):
                    # one broken folder shouldn't take the whole list down
                    continue
    return out


def extract_constraints(statement: str) -> str:
    """Pull the 'Constraints' section out of statement.md if there is one.

    Statements are written by hand so the heading varies a bit. If we can't find it we hand back
    the whole statement - the LLM can read constraints from the input section just fine.
    """
    m = re.search(r"^#+\s*constraints?\s*$(.*?)(?=^#+\s|\Z)", statement, re.I | re.M | re.S)
    if m and m.group(1).strip():
        return m.group(1).strip()
    return statement.strip()
