import re

# Demo buggy files start with "// BUG: <answer key>". It must never reach the model.
_BUG_COMMENT = re.compile(r"^\s*//\s*BUG\b.*$", re.I)


def clean(code: str) -> str:
    """Normalise submitted code before it's compiled, hashed or shown to the LLM.

    Monaco, a pasted snippet and the file on disk differ in CRLFs and trailing spaces; if we
    don't normalise, the same code produces a different prompt and the DEMO_MODE cache misses.
    """
    lines = code.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    lines = [ln.rstrip() for ln in lines if not _BUG_COMMENT.match(ln)]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines) + "\n"
