# SPAR

**Live demo: https://spar-holocron.vercel.app**

**Demo login:** username `demo`, password `spar-demo-2026` (or press **Use demo account** on the login page).
The backend runs on a free tier: the first request after a quiet spell can take up to a minute while it wakes up.

### 3-minute tour

1. **Twin**: the skill model for the seeded `spar_demo` history.
2. **Arena → ksum → buggy_overflow → Red Team It**: the hidden assumptions and the inputs that break the code.
3. **Ask Coach**: the one line where the reasoning went wrong, and one question about it.
4. **Setter mode on ksum**: which tests kill which wrong solutions.
5. **Forensics for tourist**: success by rating, time pressure, last-10-contest trend.
6. **Bug genome**: the mistakes `spar_demo` keeps making.

### PS4: test effectiveness

| Capability | What SPAR does |
| --- | --- |
| Red Team assumptions | Reads the code and lists what it silently assumes (n >= 2, the sum fits in `int`, reset between test cases...) |
| Assumption-targeted tests | Writes inputs aimed at each assumption |
| Validator | Drops any input that breaks the constraints, so it never reports a fake break |
| Brute-force differential validation | Every expected answer comes from a brute force; a test the reference disagrees with is flagged, not counted |
| Shrunk counterexamples | Failing random inputs are shrunk to the smallest case that still fails |
| Setter kill matrix | Tests × candidate solutions: kill rate, first kill, unique kills and the coverage gap |
| Stress testing | Random small tests from the problem's generator, per wrong candidate |

Also covers PS2 (contest forensics) and PS1.

**Team:** Sanvi Shan, Harshit Mishra, Shreya Bose

---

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

## Deployment

Backend on Render (Docker), frontend on Vercel.

**Backend (Render)**
1. Render → New → Blueprint → pick this repo. `render.yaml` creates one web service that builds the
   `Dockerfile` at the repo root (Python 3.12 + g++) and checks `/health`.
2. Set the env vars when Render asks:

   | Variable | Value |
   | --- | --- |
   | `OPENAI_API_KEY` | your key (optional: without it the AI features fall back to rules) |
   | `OPENAI_MODEL` | the model name. Use the one the seed cache was warmed with (`gemini-4-hydrogen`), since it is part of the cache key |
   | `OPENAI_BASE_URL` | optional, for an OpenAI-compatible API, e.g. `https://generativelanguage.googleapis.com/v1beta/openai/` for Gemini |
   | `DEMO_MODE` | `1` (preset): the Setter matrix and Mutator only serve precomputed results, never compute on the free CPU |
   | `ALLOWED_ORIGINS` | your frontend URL(s), comma-separated, no trailing slash. `*.vercel.app` is always allowed |

3. Note the service URL, e.g. `https://spar-backend.onrender.com`.

   | `MUTATE_TESTS` | random tests per new Mutator variant (default 1000, `render.yaml` sets 400) |

**Seed cache.** Render wipes the disk on every deploy and the free CPU is slow, so the answers the
tour needs are pre-computed and committed: `scripts/warm_cache.py --mutate ksum:sk_two_pointers_monotonic --seed`
fills `backend/seed_cache/` (LLM answers, Setter matrices, the Codeforces files for the tour) and
`demo/generated/` (verified Mutator variants). On startup the server copies `seed_cache/` into
`.cache/`, a cached answer is always served whatever `DEMO_MODE` says, and the Mutator returns a stored
verified variant for the same (problem, skill) at once. Re-run the script after changing a prompt,
a demo problem or the model.

User C++ runs with a 64 KB source limit and, on Linux, rlimits (512 MB memory, CPU time, 16 MB files,
64 processes) as an unprivileged user. Render's disk is ephemeral, so `.cache/` and saved notes reset
on every deploy.

**Frontend (Vercel)**
1. Vercel → Add New → Project → import this repo, set **Root Directory** to `frontend`
   (framework: Next.js, default build settings).
2. Env vars: `NEXT_PUBLIC_API_URL` = the Render URL (no trailing slash), `NEXT_PUBLIC_USE_MOCKS` = `0`.
   They are baked in at build time, so redeploy after changing them.
3. `npm install` runs `scripts/copy-monaco.mjs`, which copies the editor into `public/monaco`; nothing
   else to set up.

To test the image locally: `docker build -t spar . && docker run -p 8000:8000 -e PORT=8000 spar`.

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
