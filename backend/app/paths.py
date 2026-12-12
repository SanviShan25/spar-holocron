from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent

DEMO_PROBLEMS = ROOT / "demo" / "problems"
GENERATED = ROOT / "demo" / "generated"
PROMPTS = ROOT / "prompts"
DATA = ROOT / "data"

CACHE = BACKEND / ".cache"
BIN_CACHE = CACHE / "bin"
LLM_CACHE = CACHE / "llm"
