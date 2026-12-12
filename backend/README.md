# SPAR backend

```bash
cd backend
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env          # put OPENAI_API_KEY in it
.venv/bin/uvicorn app.main:app --reload --port 8000
.venv/bin/python -m pytest -q tests      # ~30s, no API key needed (LLM is faked)
```

Before the demo:

```bash
.venv/bin/python ../scripts/warm_cache.py     # fills .cache/llm, then set DEMO_MODE=1 in .env
```

## What's where

| Module | What |
|---|---|
| `app/runner.py`, `stress.py` | compile/run with limits, generator-driven stress + shrinking |
| `app/redteam.py`, `mutate.py`, `divergence.py` | the three AI features (with non-AI fallbacks where possible) |
| `app/llm.py` | OpenAI JSON calls, disk cache, DEMO_MODE |
| `app/twin/` | Codeforces client (rate limited, cached) and the per-skill Elo model |
| `app/growth/` | notes, bug genome + personal lint, quiz, SM-2 revision, weekly report, club insights |

Handles `spar_demo` and `meera_k` are seeded (`data/demo_users.json`, `data/demo_growth.json`), so the
Twin and every growth page have something to show without the internet. Any other handle is fetched
from the Codeforces API (one request per ~2 s, cached in `.cache/cf/`, stale cache used if CF is down).

## Things worth knowing

- **macOS has no `<bits/stdc++.h>`.** `app/cpp_include/bits/stdc++.h` is a shim added with `-I`
  on every compile, so student code compiles unchanged. Binaries also get a 256 MB stack.
- **First exec of a new binary is slow on macOS** (~300 ms of system scanning). The runner primes
  each binary right after compiling it so that cost never shows up as a TLE.
- Code is normalised (`app/usercode.py`) before Red Team / Divergence: CRLF, trailing spaces and
  the `// BUG:` answer-key comment are removed. Line numbers refer to the cleaned code, so the
  editor should show the code from `GET /problems/{id}/attempts`, not the raw file.
- LLM prompts come from `/prompts/*.md`. Until those exist, the fallbacks at the bottom of
  `app/llm.py` are used (same variables, same output schema).

## Fields beyond the CLAUDE.md contract (all additive)

| Endpoint | Extra |
|---|---|
| `POST /run` | `error`: compiler message (CE) or runtime message (RE). Optional `time_limit_ms` in the request. |
| `POST /redteam` | `tests[].source`: `llm` / `edge` / `stress`. `assumption_id` is `"edge"` or `"stress"` for tests we generated ourselves. `assumptions[].confirmed`: a test for it actually broke the code. `summary`: `{total, broken, invalid_dropped, stress_tests_run}`. `warnings`: shown when the LLM was unavailable. Broken tests come first. |
| `POST /mutate` | Optional `n_tests` (default 1000). `reason` when `status` is `rejected`. |
| `POST /divergence` | Optional `failing_input` in the request. **Send the first test with `broke && !input_truncated` from `/redteam`**, otherwise the demo cache misses. The response echoes `failing_input`. `divergence_line` can be `null`. |
| `GET /problems/{id}/attempts` | `[{name, code}]`: the demo buggy files, cleaned. |

| `POST /divergence` (2) | When OpenAI is unreachable and nothing is cached, the answer comes from the personal-lint rules and carries `"source": "offline"`. |
| `GET /twin/{handle}` | `skill_names`, `evidence` (problems per skill), `attempted`, `solved`, `source` (`seeded` or `codeforces`). |
| `GET /twin/skills` | the taxonomy as a flat list. |
| `POST /quiz/{handle}/answer` | `{question, correct}`. A wrong answer becomes a revision card. |
| `GET /quiz/{handle}` | `source`: `ai` or `bank` (`data/quiz_bank.json`, weighted by the user's genome). |
| `GET /report/{handle}/weekly` | `stats`: bugs this/last week, notes, quiz accuracy. |

Errors are always `{"error": "..."}` with a 4xx/5xx status, never a traceback.
422 = your code doesn't compile, 503 = OpenAI unreachable and nothing cached.
