# SPAR: Project Context (shared by all team members and AI coding tools)

## What we are building
SPAR is "AI that fights you, so you get better": a training tool for competitive programmers.
Hackathon: HOL0CRON (KIIT), 12 Dec 2026, 9 AM to 5 PM. Core rule of the event: tools must help
programmers solve problems THEMSELVES. SPAR must NEVER output a full solution or fixed code to the student.

Components:
1. **Solver Twin**: per-user skill model at micro-skill level (Elo-style), built from Codeforces history.
   Predicts the probability that the user solves a given problem.
2. **Red Team agent**: reads the student's code, extracts hidden assumptions (n >= 2, sum fits in int,
   array sorted, arrays reset between testcases...), generates targeted adversarial inputs, verifies
   them against a brute force, and reports which inputs BREAK the code. It never gives the fix.
3. **Mutator**: generates a NEW problem variant that targets the user's weakest micro-skill, along with
   ref solution, brute force, generator and validator, and accepts the variant ONLY if ref == brute
   on 500-2000 random small tests (differential verification).
4. **Divergence Coach**: from a wrong attempt, finds the single point where the reasoning diverged and
   asks ONE Socratic question. No code, no full solution.

## Hard constraints
- Machines: 2 MacBooks (10-12 GB RAM). **No Docker, no local LLMs.** Plus one HP laptop (browser only).
- LLM: OpenAI API via `OPENAI_API_KEY` and `OPENAI_MODEL` env vars. Always request JSON output
  (`response_format={"type":"json_object"}`), low temperature, and validate the JSON before use.
- Every LLM call is cached on disk (hash of prompt → response). `DEMO_MODE=1` means serve from cache
  first, so the live demo never depends on the network.
- User code is C++17 only: `g++ -std=c++17 -O2`. Run with a timeout via subprocess, cap the output size,
  never use `shell=True` with user input.
- Demo runs locally on a Mac. Backend on :8000, frontend on :3000.
- Keep it simple and working over clever. A feature that runs reliably beats a broken advanced one.

## Repo layout
```
/backend            FastAPI app (Python 3.11)
  app/main.py       app + CORS for http://localhost:3000
  app/runner.py     compile/run/compare            (owner: A)
  app/stress.py     generator-driven stress + shrink (A)
  app/redteam.py    Red Team agent               (A)
  app/mutate.py     Mutator + differential verify (A)
  app/divergence.py Divergence Coach             (A)
  app/llm.py        OpenAI client + disk cache   (A)
  app/twin/         Solver Twin: cf_client.py, model.py, router.py (owner: B)
  app/growth/       Notes, Bug Genome, Quizzes, Revision, Company insights (owner: C)
  .data/users/      per-user JSON store for C's features (gitignored)
  .cache/           llm/, cf/, bin/  (gitignored)
/frontend           Next.js (App Router, TypeScript, Tailwind, @monaco-editor/react) (owner: B)
  app/notes, app/genome, app/quiz, app/revise, app/company   pages owned by C (B owns layout, nav, lib/api.ts)
/prompts            redteam.md, mutator.md, divergence.md, tagging.md, notes.md, genome.md, quiz.md (owner: C)
/data               taxonomy.json, problem_skills.json, seed_company.json
/demo/problems/<id>/  statement.md, meta.json, ref.cpp, brute.cpp, gen.py, validator.py, buggy_*.cpp
/demo/generated/      accepted Mutator variants
```

## Problem folder contract (`/demo/problems/<id>/`)
- `meta.json`: `{"id","title","rating","micro_skills":[ids],"time_limit_ms":2000}`
- `gen.py`: `python3 gen.py <seed> <max_n>` prints ONE complete input to stdout (deterministic per seed).
- `validator.py`: reads input from stdin, exits 0 if valid for the constraints, non-zero otherwise.
- `brute.cpp`: obviously-correct slow solution, fine for small n.
- `ref.cpp`: correct fast solution.
- `buggy_*.cpp`: intentionally wrong solutions for the demo (e.g. buggy_n1.cpp, buggy_overflow.cpp, wrong_greedy.cpp).

## API contract (backend)
```
POST /run                 {code, input}                 -> {stdout, time_ms, verdict}   verdict: OK|TLE|RE|CE
POST /redteam             {problem_id, code}            -> {assumptions:[...], tests:[{assumption_id, input, expected, got, verdict, broke}]}
POST /mutate              {problem_id, weak_skill}      -> {variant_id, title, statement, skill_targeted, verified:{tests_run, passed}, status}  status: verified|rejected
POST /divergence          {problem_id, wrong_code}      -> {divergence_line, wrong_decision, question}
GET  /twin/{handle}                                     -> {handle, skills:{skill_id: rating}, weakest:[skill_id], recommended:[{problem_id, name, rating, p_solve}]}
GET  /twin/{handle}/predict/{problem_id}                -> {p_solve}
GET  /problems                                          -> [{id, title, rating, micro_skills}]
GET  /problems/{id}                                     -> {id, title, statement, rating, micro_skills}
GET  /company/insights                                  -> seeded aggregated mistake heatmap from /data/seed_company.json

# Growth features (owner: C), mounted under the same app via app/growth/router.py
POST /notes/draft         {handle, problem_id, code, redteam?}  -> {note_id, title, key_observation, mistake_fixed, complexity, skills[], revise_question}
PUT  /notes/{note_id}     {handle, ...edited fields}            -> saved note
GET  /notes/{handle}      ?skill=&q=                            -> [notes]
POST /genome/record       {handle, problem_id, wrong_code, ac_code} -> {category, description, line}
GET  /genome/{handle}                                           -> {categories:{category: count}, recent:[...], top_warning}
POST /genome/precheck     {handle, code}                        -> {warnings:[{category, message, line}]}   personal lint
GET  /quiz/{handle}       ?n=5                                  -> {questions:[{id, type, code?, question, options[], answer_index, explanation}]}
GET  /revise/{handle}/today                                     -> {items:[{item_id, type: quiz|note|resolve, ref_id, title}]}
POST /revise/{handle}/review {item_id, grade 0-5}               -> {next_due}
GET  /report/{handle}/weekly                                    -> {summary, improved[], still_weak[], plan[]}
```
Bug Genome categories (fixed list): boundary, overflow, reset_multitest, off_by_one, wrong_greedy,
complexity, uninitialized, io_format, other.

## LLM output schemas (prompts in /prompts must produce exactly these)
- Red Team:
  `{"assumptions":[{"id":"a1","description":"...","line":12,"category":"boundary|overflow|ordering|reset|complexity|other"}],
    "tests":[{"assumption_id":"a1","input":"<full stdin>"}]}`
- Mutator:
  `{"title","statement","constraints","skill_targeted","ref_cpp","brute_cpp","gen_py","validator_py"}`
- Divergence:
  `{"divergence_line":12,"wrong_decision":"...","question":"..."}`  (must not contain code)
- Tagging:
  `{"problem_id":"1520D","micro_skills":["sk_two_pointers_monotonic"],"confidence":0.8}`

## Solver Twin model (simple, explainable)
- Each micro-skill has a rating R_s (start 1200).
- For each problem the user attempted (first-attempt outcome: 1 if eventually AC, 0 if never AC)
  with rating D and skills S: `E = 1/(1+10^((D - R_s)/400))`, `R_s += K*(outcome - E)/|S|`, with K=32.
- Prediction for problem P: `R_eff = 0.5*min(R_s) + 0.5*mean(R_s)` over P's skills, then
  `p_solve = 1/(1+10^((D - R_eff)/400))`.
- Recommended problems: unsolved, p_solve in [0.55, 0.70], prefer the weakest skills.
- CF API: respect ~1 request per 2 seconds, and cache responses in backend/.cache/cf.

## Working rules
- Each person works on their own branch (`a-engine`, `b-product`, `c-content`) and merges to `main` often.
- Never edit another owner's files without telling them.
- The frontend must work with mocks (`NEXT_PUBLIC_USE_MOCKS=1`) when the backend is not ready.
- Feature freeze at 3:00 PM on 12 Dec. After that, only bug fixes.
