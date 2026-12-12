# SPAR

**AI that fights you, so you get better.** A sparring partner for competitive programmers, built
for HOL0CRON at KIIT.

Most AI coding tools hand you the answer. SPAR doesn't. It reads your solution, works out what you
quietly assumed (`n >= 2`, the sum fits in an `int`, the array is reset between test cases...), and
throws inputs at exactly those assumptions. You get the input that breaks your code and one good
question about it. Fixing it is your job.

## What's in it

- **Solver Twin.** One Elo rating per micro-skill (18 of them), rebuilt from your Codeforces
  history. Predicts how likely you are to solve a problem and recommends ones in the 55-70% band.
- **Red Team.** Finds hidden assumptions in your code, writes targeted inputs, drops any input
  the validator rejects (so it never reports a fake break), checks each one against a brute force,
  and adds 200 random stress tests shrunk to the smallest failing case.
- **Divergence Coach.** Points at the one line where your reasoning went wrong and asks a single
  question. Answers that look like code are rejected and retried.
- **Mutator.** Writes a brand new problem aimed at your weakest skill, with ref, brute, generator
  and validator. It is only shown if ref and brute agree on 1000 random inputs.
- **Growth.** Auto-drafted notes, a Bug Genome of the mistakes you keep making, a personal lint
  that checks new code for them, quizzes, spaced-repetition revision and a weekly report. Plus a
  club view that aggregates the genome across a cohort.

## Running it

You need Python 3.11, Node 20+, and `g++` (Xcode command line tools on a Mac).

```bash
# backend, on :8000
cd backend
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env            # add OPENAI_API_KEY
.venv/bin/uvicorn app.main:app --port 8000

# frontend, on :3000
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. The handle box at the bottom left starts as `spar_demo`, a seeded
history that works offline. Type any real Codeforces handle to build a twin from live data.

Without an OpenAI key everything still runs: the Red Team falls back to edge and stress tests, the
Coach to pattern rules, notes and quizzes to templates and a question bank.

### Before the demo

```bash
cd backend
.venv/bin/python ../scripts/warm_cache.py    # runs every AI call once and caches it
# then set DEMO_MODE=1 in backend/.env
```

With `DEMO_MODE=1` every cached answer is served from disk, so venue wifi doesn't matter.

### Tests

```bash
cd backend && .venv/bin/python -m pytest -q tests     # ~30 s, no API key needed
```

## Demo problems

| Problem | Skill | Attempts that break |
|---|---|---|
| Quiet Neighbours (`pairgap`) | sort, then neighbours; n = 1 | `buggy_n1`, `wrong_no_sort` |
| Ledger Stretches (`ksum`) | prefix sums + counting, overflow | `buggy_overflow`, `wrong_two_pointers` |
| Lonely Stamps (`stamps`) | multi-test reset, complexity | `buggy_reset`, `buggy_quadratic` (TLE) |
| Exact Change at the Canteen (`coins`) | greedy vs DP | `wrong_greedy` |
| Sum of Two... Thousand (`sum2`) | overflow (warm-up) | `buggy_overflow` |

Each lives in `demo/problems/<id>/` with a statement, ref, brute force, generator and validator.
Every buggy file was checked to actually break, and every ref against its brute force.

A good five-minute run: Twin (weakest skill is greedy) → Arena → Ledger Stretches → load
`buggy_overflow` → Red team it → Ask coach → fix it yourself → Red team again → Log the fix →
Bug Genome → Mutator on the weakest skill.

## Layout

```
backend/   FastAPI: engine (runner, stress, redteam, mutate, divergence, llm), twin/, growth/
frontend/  Next.js App Router, Tailwind, Monaco
prompts/   the LLM prompts, one markdown file each
data/      skill taxonomy, Codeforces snapshot, seeded users, quiz bank, club data
demo/      hand-made problems, and Mutator output in demo/generated/
scripts/   warm_cache.py
```

C++17 only (`g++ -std=c++17 -O2`). User code runs as a subprocess with a time limit and an output
cap, never through a shell. No Docker, no local models.
