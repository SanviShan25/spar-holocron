"""Copy the committed warm cache (backend/seed_cache/<kind>/*) into backend/.cache/<kind>/ at startup.

Render's free tier wipes the disk on every deploy, so the LLM answers and Setter matrices warmed by
scripts/warm_cache.py ship in the repo and are restored here. Files already in .cache are left alone.
"""
import logging
import shutil

from .paths import BACKEND, CACHE

log = logging.getLogger("spar.seed")

SEED = BACKEND / "seed_cache"
KINDS = ("llm", "setter", "cf")


def restore() -> int:
    copied = 0
    for kind in KINDS:
        src = SEED / kind
        if not src.is_dir():
            continue
        dest = CACHE / kind
        dest.mkdir(parents=True, exist_ok=True)
        for f in src.iterdir():
            if f.is_file() and f.suffix == ".json" and not (dest / f.name).exists():
                # plain copy (fresh mtime), so the Codeforces cache counts as fresh after a deploy
                shutil.copyfile(f, dest / f.name)
                copied += 1
    if copied:
        log.info("restored %d cache files from seed_cache/", copied)
    return copied
