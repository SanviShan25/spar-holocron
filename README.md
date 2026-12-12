<div align="center">

# SPAR.

### AI that fights you, so you get better.

An adversarial AI-powered training platform for competitive programmers.

**Don't just solve problems. Learn why your solutions fail.**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?style=for-the-badge&logo=nextdotjs)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![C++](https://img.shields.io/badge/C++-17-00599C?style=for-the-badge&logo=cplusplus)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)

[Live Demo](https://spar-holocron.vercel.app) •
[Features](#-key-features) •
[Screenshots](#-platform-preview) •
[Installation](#-getting-started) •
[Team](#-team)

Built for **HOL0CRON Hackathon | KIIT University**

</div>

---

## Overview

Most AI coding assistants help programmers by giving them answers.

**SPAR takes the opposite approach.**

Instead of solving problems for users, SPAR acts as an adversarial
training partner that deliberately challenges their solutions,
identifies hidden assumptions, generates targeted counterexamples,
and helps them understand their recurring mistakes.

It combines personalized skill modeling, adversarial testing,
contest analytics, verified problem generation, and spaced
repetition into a single competitive programming ecosystem.

The goal is not to make programmers dependent on AI.

**The goal is to make them better without it.**

---

## The Problem

Competitive programmers often face challenges that existing
coding platforms do not adequately address:

- Passing sample test cases but failing hidden tests.
- Repeating the same implementation mistakes across contests.
- Practicing problems without understanding individual weaknesses.
- Receiving AI-generated solutions instead of developing reasoning.
- Forgetting previously learned problem-solving techniques.
- Difficulty evaluating the effectiveness of test cases.

SPAR addresses these challenges through personalized,
adversarial and evidence-driven training.

---

## Live Demo

**Website:** https://spar-holocron.vercel.app

| Credential | Value |
|---|---|
| Username | `demo` |
| Password | `spar-demo-2026` |
| Demo Codeforces Handle | `spar_demo` |

Alternatively, click **Use demo account** on the login page.

> [!NOTE]
> The backend is hosted on Render's free tier. The first request
> after inactivity may take up to 60 seconds while the server
> wakes up.

---

## 📸 Platform Preview

### 01 — Dashboard

A centralized overview of programming performance, skill
ratings, recurring mistakes, learning activity and revision tasks.

![SPAR Dashboard](screenshots/dashboard.png)

### 02 — Solver Twin

A personalized skill model built from Codeforces submission
history. SPAR maintains individual Elo ratings across 18
micro-skills and estimates the probability of solving a problem.

![Solver Twin](screenshots/solver-twin.png)

### 03 — Arena

An adversarial coding environment where users submit their
solutions and challenge the Red Team to discover valid inputs
that break their code.

Instead of revealing the correct solution, SPAR encourages
users to identify and repair their own reasoning.

![Arena](screenshots/arena.png)

### 04 — Problem Mutator

Generates new programming problems specifically designed
around a user's weakest skills.

Each generated problem includes a reference solution,
brute-force solution, test generator and validator.

![Problem Mutator](screenshots/mutator.png)

### 05 — Bug Genome

A personalized record of recurring programming mistakes.

SPAR categorizes bugs, tracks improvement over time and
uses historical mistakes to provide personalized code warnings.

![Bug Genome](screenshots/bug-genome.png)

### 06 — Intelligent Notes

Automatically drafts learning notes after users solve problems,
capturing important observations, mistakes, techniques and
reflection questions.

![Intelligent Notes](screenshots/notes.png)

### 07 — Spaced Repetition

A personalized revision system built from previous mistakes,
saved notes, missed quiz questions and problems that need
to be revisited.

![Spaced Repetition](screenshots/revision.png)

---

## 🚀 Key Features

| Feature | Description |
|---|---|
| Solver Twin | Personalized Elo-based modeling across 18 programming micro-skills. |
| Red Team | Discovers hidden assumptions and generates targeted counterexamples. |
| Divergence Coach | Identifies reasoning errors through guided questions rather than solutions. |
| Problem Mutator | Generates verified problems targeting individual weaknesses. |
| Setter Mode | Evaluates test effectiveness against multiple incorrect solutions. |
| Contest Forensics | Analyzes contest performance, rating trends and time pressure. |
| Bug Genome | Tracks and categorizes recurring programming mistakes. |
| Personal Lint | Checks new submissions for historically recurring mistakes. |
| Intelligent Notes | Captures problem-solving insights and mistakes for future learning. |
| Adaptive Quizzes | Reinforces concepts using previous mistakes and weak skills. |
| Spaced Repetition | Schedules personalized revision sessions. |
| Weekly Reports | Tracks improvement and recommends future training activities. |
| Club View | Aggregates learning patterns and bug categories across a cohort. |

---

## What Makes SPAR Different?

| Conventional Coding Assistants | SPAR |
|---|---|
| Generate complete solutions | Challenges existing solutions |
| Provide direct fixes | Provides counterexamples and guided questions |
| Focus on individual problems | Builds a continuous learning profile |
| Recommend generic practice | Targets individual micro-skill weaknesses |
| Generate tests without guaranteed validation | Validates inputs and checks expected outputs against brute force |
| Limited awareness of recurring mistakes | Maintains a personalized Bug Genome |
| Focus on immediate problem completion | Focuses on long-term independent problem-solving ability |

SPAR transforms AI from a solution provider into an adversarial
learning partner.

---

## Hackathon Problem Statements

### Primary Track — PS4: Test Effectiveness

SPAR evaluates whether test cases actually expose incorrect
solutions rather than simply increasing the number of tests.

| Capability | Implementation |
|---|---|
| Red Team Assumptions | Identifies implicit assumptions such as integer limits, minimum input sizes and state reset requirements. |
| Assumption-Targeted Tests | Generates inputs specifically designed to challenge discovered assumptions. |
| Input Validation | Rejects inputs that violate problem constraints. |
| Differential Validation | Compares reference and brute-force outputs to detect inconsistent expected answers. |
| Counterexample Shrinking | Reduces failing random inputs while preserving the failure. |
| Setter Kill Matrix | Measures which tests expose which incorrect candidate solutions. |
| Coverage Analysis | Identifies first kills, unique kills, kill rates and remaining coverage gaps. |
| Stress Testing | Executes randomized small tests against incorrect candidate solutions. |

### Additional Tracks

- **PS1 — Training Infrastructure:** Personalized skill modeling,
  targeted problem generation and adaptive learning.
- **PS2 — Contest Forensics:** Contest performance analysis,
  success rates, rating trends and time-pressure analysis.

---

## How SPAR Works

```mermaid
flowchart TD
    A[Codeforces Submission History] --> B[Solver Twin]
    B --> C[Micro-Skill Elo Ratings]
    C --> D[Personalized Problem Selection]
    D --> E[User Writes Solution]
    E --> F[Red Team Engine]
    F --> G[Hidden Assumption Analysis]
    G --> H[Targeted and Random Test Generation]
    H --> I[Input Validator]
    I --> J[Differential Testing]
    J --> K[Counterexample Shrinking]
    K --> L[Divergence Coach]
    L --> M[User Fixes Solution]
    M --> N[Bug Genome]
    N --> O[Notes and Quizzes]
    O --> P[Spaced Repetition]
    P --> D
    C --> Q[Problem Mutator]
    Q --> D
```

### 1. Solver Twin

SPAR maintains an individual Elo rating for each of 18
programming micro-skills using Codeforces submission history.

The model estimates problem-solving probability and recommends
problems within a challenging but achievable 55–70% success band.

### 2. Adversarial Red Team

The Red Team analyzes submitted code to discover assumptions
that may not hold for every valid input.

Examples include:

- Assuming an array contains at least two elements.
- Assuming an integer can store every possible sum.
- Forgetting to reset global variables between test cases.
- Applying a greedy strategy without proving its correctness.
- Assuming that a two-pointer approach works for every input.

The engine generates assumption-targeted inputs and 200 random
stress tests, validates them and compares outputs against a
brute-force implementation.

Failing random inputs are then reduced to smaller counterexamples.

### 3. Divergence Coach

Rather than providing a corrected implementation, the coach
points towards the reasoning error and asks a focused question.

Responses resembling complete code solutions are rejected
and retried.

The programmer remains responsible for fixing the solution.

### 4. Verified Problem Generation

The Mutator generates problems targeting weak micro-skills,
together with:

- Problem statement
- Reference solution
- Brute-force solution
- Test generator
- Input validator

By default, a generated problem is presented only after the
reference and brute-force implementations agree on 1,000
randomly generated inputs.

This test count is configurable for resource-constrained
deployments.

### 5. Continuous Learning

Every discovered mistake contributes to the user's Bug Genome.

The platform uses these patterns to support personalized lint
warnings, notes, quizzes, revision sessions and weekly reports.

---

## Technical Architecture

```mermaid
flowchart TB
    U[User] --> FE[Next.js Frontend]
    FE --> API[FastAPI Backend]

    API --> TWIN[Solver Twin]
    API --> ENGINE[Adversarial Testing Engine]
    API --> GROWTH[Learning and Growth Engine]

    TWIN --> CF[Codeforces API]
    TWIN --> SKILLS[Skill Taxonomy]

    ENGINE --> LLM[OpenAI-Compatible LLM]
    ENGINE --> RUNNER[C++17 Execution Runner]
    ENGINE --> VALIDATOR[Input Validator]
    ENGINE --> BRUTE[Brute Force and Reference Solutions]

    GROWTH --> BUGS[Bug Genome]
    GROWTH --> NOTES[Notes and Quizzes]
    GROWTH --> REVISION[Revision Scheduler]

    API --> CACHE[Local and Seed Cache]
```

---

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js, React, Tailwind CSS |
| Code Editor | Monaco Editor |
| Backend | Python, FastAPI, Uvicorn |
| AI Integration | OpenAI-compatible LLM API |
| Code Execution | C++17, g++, Python subprocess |
| Testing | Pytest, differential testing, stress testing |
| Skill Modeling | Elo-based micro-skill ratings |
| External Data | Codeforces API |
| Storage | Local files and seed cache |
| Frontend Deployment | Vercel |
| Backend Deployment | Render, Docker |
| Version Control | Git, GitHub |

---

## 📦 Getting Started

### Prerequisites

Ensure the following are installed:

- Python 3.11
- Node.js 20 or later
- npm
- g++
- Git

For macOS, install the Xcode command line tools if needed:

```bash
xcode-select --install
```

### 1. Clone the Repository

```bash
git clone https://github.com/SanviShan25/spar-holocron.git

cd spar-holocron
```

### 2. Backend Setup

```bash
cd backend

python3.11 -m venv .venv

.venv/bin/pip install -r requirements.txt

cp .env.example .env
```

Add your API key to the `.env` file:

```env
OPENAI_API_KEY=your_api_key
```

Start the backend:

```bash
.venv/bin/uvicorn app.main:app --port 8000
```

Backend URL:

```text
http://localhost:8000
```

### 3. Frontend Setup

Open a new terminal from the repository root:

```bash
cd frontend

npm install

npm run dev
```

Open the application:

```text
http://localhost:3000
```

### Running Without an API Key

SPAR supports fallback functionality without an OpenAI API key.

| Feature | Fallback |
|---|---|
| Red Team | Edge-case and randomized stress testing |
| Divergence Coach | Pattern-based reasoning rules |
| Notes | Predefined learning templates |
| Quizzes | Built-in question bank |
| Solver Twin | Seeded or live Codeforces submission data |

The seeded `spar_demo` handle works without fetching live
Codeforces history.

---

## Demo Walkthrough

### Three-Minute Tour

1. Open **Solver Twin** using the seeded `spar_demo` handle.
2. Navigate to **Arena → Ledger Stretches (`ksum`)**.
3. Load the `buggy_overflow` solution.
4. Click **Red Team It** to discover breaking inputs.
5. Select **Ask Coach** to investigate the reasoning error.
6. Open **Setter Mode** to inspect the test kill matrix.
7. Explore **Contest Forensics** using the `tourist` handle.
8. Open **Bug Genome** to view recurring mistakes.

### Complete Learning Workflow

```text
Solver Twin
    ↓
Identify weakest skill
    ↓
Select a problem in Arena
    ↓
Submit a solution
    ↓
Red Team discovers a counterexample
    ↓
Divergence Coach asks a question
    ↓
User fixes the solution independently
    ↓
Red Team validates the revised attempt
    ↓
Log the fix in Bug Genome
    ↓
Generate targeted practice using Mutator
    ↓
Reinforce learning through spaced repetition
```

---

## Demo Problems

| Problem | Target Skill | Incorrect Solutions |
|---|---|---|
| Quiet Neighbours (`pairgap`) | Sorting, neighbouring elements, small input sizes | `buggy_n1`, `wrong_no_sort` |
| Ledger Stretches (`ksum`) | Prefix sums, counting, integer overflow | `buggy_overflow`, `wrong_two_pointers` |
| Lonely Stamps (`stamps`) | Multi-test reset, time complexity | `buggy_reset`, `buggy_quadratic` |
| Exact Change at the Canteen (`coins`) | Greedy vs dynamic programming | `wrong_greedy` |
| Sum of Two... Thousand (`sum2`) | Integer overflow | `buggy_overflow` |

Each problem is stored under:

```text
demo/problems/<problem_id>/
```

Each includes a problem statement, reference solution,
brute-force solution, test generator and validator.

The included incorrect solutions have been checked to fail,
and reference solutions have been tested against their
brute-force implementations.

---

## Testing

Run the backend test suite:

```bash
cd backend

.venv/bin/python -m pytest -q tests
```

The test suite takes approximately 30 seconds and does not
require an API key.

SPAR uses multiple validation mechanisms:

- Input constraint validation
- Brute-force differential testing
- Reference solution comparison
- Randomized stress testing
- Counterexample shrinking
- Candidate solution kill matrices
- Execution time and output limits

---

## Offline Demo and Cache

To prepare the application for a hackathon demonstration:

```bash
cd backend

.venv/bin/python ../scripts/warm_cache.py
```

Then update `backend/.env`:

```env
DEMO_MODE=1
```

Previously cached AI responses can be served directly from disk,
reducing dependence on live API requests.

For generating and seeding a verified Mutator variant:

```bash
.venv/bin/python ../scripts/warm_cache.py \
  --mutate ksum:sk_two_pointers_monotonic \
  --seed
```

The generated assets are stored in:

```text
backend/seed_cache/
demo/generated/
```

On startup, the backend copies the seed cache into `.cache/`.

Cached responses are served whenever available, regardless of
the `DEMO_MODE` setting.

Rebuild the cache after changing prompts, demo problems or
the configured model.

---

## Deployment

### Backend — Render

1. Open Render and select **New → Blueprint**.
2. Connect this GitHub repository.
3. Render uses `render.yaml` to create the backend service.
4. The root `Dockerfile` builds the Python 3.12 and g++
   execution environment.
5. The service health endpoint is `/health`.

Configure the following environment variables:

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | API key. Optional when using fallback functionality. |
| `OPENAI_MODEL` | Model identifier. Use `gemini-4-hydrogen` to match the existing seed cache. |
| `OPENAI_BASE_URL` | Optional OpenAI-compatible API endpoint. |
| `DEMO_MODE` | Set to `1` for precomputed Setter and Mutator results. |
| `ALLOWED_ORIGINS` | Comma-separated frontend URLs without trailing slashes. |
| `MUTATE_TESTS` | Number of validation tests per generated variant. Default: 1000. Render configuration: 400. |

For a Gemini-compatible endpoint:

```env
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
```

The configured CORS policy also allows `*.vercel.app`.

### Frontend — Vercel

1. Open Vercel and select **Add New → Project**.
2. Import this GitHub repository.
3. Set the root directory to `frontend`.
4. Select Next.js as the framework.
5. Configure the environment variables.

```env
NEXT_PUBLIC_API_URL=https://your-backend.onrender.com
NEXT_PUBLIC_USE_MOCKS=0
```

Redeploy the frontend after modifying environment variables,
as they are embedded during the build process.

The installation process automatically copies Monaco Editor
assets into `public/monaco` using `scripts/copy-monaco.mjs`.

### Local Docker Deployment

```bash
docker build -t spar .

docker run -p 8000:8000 -e PORT=8000 spar
```

---

## Code Execution and Safety

SPAR supports C++17 submissions compiled using:

```bash
g++ -std=c++17 -O2
```

User code executes through subprocesses rather than shell
commands.

Execution restrictions include:

| Resource | Limit |
|---|---|
| Source code size | 64 KB |
| Memory on Linux | 512 MB |
| File size on Linux | 16 MB |
| Process count on Linux | 64 |
| CPU time | Restricted |
| Output size | Restricted |

The deployed execution environment runs user code under an
unprivileged user with Linux resource limits.

These restrictions reduce execution risks but should not be
treated as complete isolation for arbitrary untrusted code.

---

## Current Limitations

- User-submitted code currently supports C++17 only.
- Render's free tier may introduce cold-start delays.
- The free deployment serves precomputed Setter and Mutator
  results in demo mode.
- Render's ephemeral storage means saved notes and local cache
  data may reset after deployment.
- Randomized differential testing increases confidence but does
  not constitute a formal proof of correctness.
- Live AI functionality depends on the configured API provider.

---

## Project Structure

```text
spar-holocron/
│
├── backend/               # FastAPI backend
│   ├── app/
│   │   ├── engine/        # Runner, stress testing, Red Team,
│   │   │                  # Mutator, divergence and LLM logic
│   │   ├── twin/          # Personalized skill modeling
│   │   └── growth/        # Bug Genome, notes and revision
│   ├── tests/             # Backend test suite
│   └── seed_cache/        # Precomputed demo responses
│
├── frontend/              # Next.js frontend
├── prompts/               # LLM prompt templates
├── data/                  # Skill taxonomy, seeded users,
│                          # Codeforces snapshots and quiz data
├── demo/
│   ├── problems/          # Handcrafted programming problems
│   └── generated/         # Verified Mutator variants
│
├── scripts/
│   └── warm_cache.py      # Demo cache preparation
│
├── screenshots/           # Platform screenshots
│   ├── dashboard.png
│   ├── solver-twin.png
│   ├── arena.png
│   ├── mutator.png
│   ├── bug-genome.png
│   ├── notes.png
│   └── revision.png
│
├── Dockerfile
├── render.yaml
└── README.md
```

---

## Future Scope

Potential extensions to SPAR include:

- Support for Python, Java and additional programming languages.
- Persistent database storage for long-term learning profiles.
- Integration with additional competitive programming platforms.
- Stronger isolation for untrusted code execution.
- Advanced contest performance prediction.
- Collaborative training environments for programming clubs.
- More granular skill modeling and personalized learning paths.
- Larger verified problem banks and test coverage analytics.

---

## 👥 Team

Built collaboratively for **HOL0CRON Hackathon 2026**
at KIIT University.

| Team Member |
|---|
| Sanvi Shan |
| Harshit Mishra |
| Shreya Bose |

---

<div align="center">

## SPAR.

**Find the flaw. Break the assumption. Build the skill.**

AI that fights you, so you get better.

[Try SPAR](https://spar-holocron.vercel.app) •
[GitHub Repository](https://github.com/SanviShan25/spar-holocron)

⭐ Star this repository if you find SPAR interesting.

</div>
