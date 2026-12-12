# SPAR frontend

Next.js (App Router) + Tailwind + Monaco.

```bash
npm install           # also copies Monaco into public/monaco so the editor works offline
cp .env.example .env.local
npm run dev           # http://localhost:3000, expects the backend on :8000
npm run mock          # same, but every API call is answered from lib/mock-data.json
```

## Layout

| Path | What |
|---|---|
| `app/page.tsx` | Solver Twin: skill ladder, weakest skills, recommended problems |
| `app/arena/` | problem list, and the workspace (statement, editor, Red Team, Coach, Run, Check) |
| `app/mutate/` | Mutator: pick a skill, get a verified variant |
| `app/genome/` | Bug Genome + weekly report |
| `app/notes`, `quiz`, `revise`, `company` | growth features |
| `lib/api.ts` | every backend call lives here; mock mode switches in this file only |
| `lib/mock-data.json` | real backend responses for `spar_demo`, regenerate when the API changes |

## Notes

- Code in the editor is saved per problem in `localStorage` (`spar.code.<id>`), so a refresh mid-demo
  doesn't lose it.
- The Coach is sent the first Red Team input with `broke && !input_truncated`. The backend's cache
  warmer uses the same rule; change one, change both, or DEMO_MODE stops hitting the cache.
- Styling is plain CSS variables in `app/globals.css` (paper, ink, one red). Custom classes sit
  in `@layer components` so Tailwind utilities can still override them.
