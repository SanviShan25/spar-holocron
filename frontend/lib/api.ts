import * as mock from "./mocks";
import type {
  Attempt, CompanyInsights, DivergenceResult, ForensicsResponse, Genome, LintWarning, MutateResult, Note, Problem,
  ProblemSummary, QuizQuestion, RedTeamResult, RunResult, Session, SetterResult, Skill, Today, Twin, User, Weekly,
} from "./types";

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const USE_MOCKS = process.env.NEXT_PUBLIC_USE_MOCKS === "1";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

// ---- waking the free server ------------------------------------------------------------------
// Render's free tier sleeps when idle: the first requests fail (network error, a bare 502/503) or
// hang until it boots. We retry those with backoff and tell the UI, which shows a "waking up" notice.

const RETRIES = 4;
const BACKOFF_MS = [2_000, 5_000, 10_000, 20_000];
const GET_TIMEOUT_MS = 45_000;
const POST_TIMEOUT_MS = 240_000; // the Mutator can legitimately take minutes

type WakeListener = (waking: boolean) => void;
const wakeListeners = new Set<WakeListener>();
let wakingCount = 0;

export function onWaking(fn: WakeListener) {
  wakeListeners.add(fn);
  fn(wakingCount > 0);
  return () => {
    wakeListeners.delete(fn);
  };
}

function setWaking(delta: number) {
  const before = wakingCount > 0;
  wakingCount = Math.max(0, wakingCount + delta);
  if (before !== wakingCount > 0) wakeListeners.forEach((fn) => fn(wakingCount > 0));
}

class Retryable extends Error {}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

async function once<T>(path: string, init: RequestInit | undefined, timeoutMs: number): Promise<T> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      ...init,
      signal: ctrl.signal,
      headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    });
  } catch {
    throw new Retryable(ctrl.signal.aborted ? "timeout" : "network"); // asleep, booting, or offline
  } finally {
    clearTimeout(timer);
  }
  const body = await res.json().catch(() => null);
  // a bare 502/503 comes from Render's proxy while the server boots; ours always carry {"error"}
  if ((res.status === 502 || res.status === 503) && !body?.error) throw new Retryable(`HTTP ${res.status}`);
  if (!res.ok) throw new ApiError(body?.error || `Request failed (${res.status})`, res.status);
  return (body ?? {}) as T;
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const timeoutMs = init?.method && init.method !== "GET" ? POST_TIMEOUT_MS : GET_TIMEOUT_MS;
  let waking = false;
  try {
    for (let attempt = 0; ; attempt++) {
      try {
        return await once<T>(path, init, timeoutMs);
      } catch (e) {
        if (!(e instanceof Retryable)) throw e;
        if (attempt >= RETRIES) {
          throw new ApiError(
            `Can't reach the SPAR server at ${BASE} (${e.message}). The free server may still be starting; try again in a minute.`,
            0,
          );
        }
        if (!waking) {
          waking = true;
          setWaking(1);
        }
        await sleep(BACKOFF_MS[attempt]);
      }
    }
  } finally {
    if (waking) setWaking(-1);
  }
}

/** Called once on app load so the server starts booting before the first real request. */
export function wake(): Promise<unknown> {
  if (USE_MOCKS) return Promise.resolve(null);
  return req<{ ok: boolean }>("/health").catch(() => null);
}

const post = <T>(path: string, data: unknown) => req<T>(path, { method: "POST", body: JSON.stringify(data) });
const put = <T>(path: string, data: unknown) => req<T>(path, { method: "PUT", body: JSON.stringify(data) });

// pretend the network exists so loading states still show up in mock mode
const later = <T>(v: T, ms = 400): Promise<T> => new Promise((r) => setTimeout(() => r(structuredClone(v)), ms));
const enc = encodeURIComponent;

// mock mode has no backend, so accounts are faked in the browser (good enough to click through)
const mockSession = (username: string, handle = "spar_demo"): Session => ({
  token: `mock.${username}`,
  user: { username, name: username === "demo" ? "Demo account" : username, handle },
});
const bearer = (token: string) => ({ headers: { Authorization: `Bearer ${token}` } });

export const auth = {
  login: (username: string, password: string) =>
    USE_MOCKS ? later(mockSession(username.toLowerCase())) : post<Session>("/auth/login", { username, password }),
  signup: (username: string, password: string, handle: string, name: string) =>
    USE_MOCKS
      ? later(mockSession(username.toLowerCase(), handle || "spar_demo"))
      : post<Session>("/auth/signup", { username, password, handle, name }),
  demo: () => (USE_MOCKS ? later(mockSession("demo"), 200) : post<Session>("/auth/demo", {})),
  me: (token: string) =>
    USE_MOCKS ? later(mockSession(token.replace(/^mock\./, "")).user, 50) : req<User>("/auth/me", bearer(token)),
  setHandle: (token: string, handle: string) =>
    USE_MOCKS
      ? later({ ...mockSession(token.replace(/^mock\./, "")).user, handle }, 50)
      : req<User>("/auth/me/handle", { method: "PUT", body: JSON.stringify({ handle }), ...bearer(token) }),
};

export const api = {
  problems: () => (USE_MOCKS ? later(mock.problems) : req<ProblemSummary[]>("/problems")),
  problem: (id: string) => (USE_MOCKS ? later(mock.problem(id)) : req<Problem>(`/problems/${enc(id)}`)),
  attempts: (id: string) => (USE_MOCKS ? later(mock.attempts(id)) : req<Attempt[]>(`/problems/${enc(id)}/attempts`)),

  run: (code: string, input: string) => (USE_MOCKS ? later(mock.run, 300) : post<RunResult>("/run", { code, input })),
  redteam: (problem_id: string, code: string) =>
    USE_MOCKS ? later(mock.redteam, 1800) : post<RedTeamResult>("/redteam", { problem_id, code }),
  setter: (problem_id: string, refresh = false) =>
    USE_MOCKS
      ? Promise.reject(new ApiError("Setter mode needs the real backend (no mock data).", 0))
      : post<SetterResult>("/redteam/setter", { problem_id, refresh }),
  mutate: (problem_id: string, weak_skill: string) =>
    USE_MOCKS ? later(mock.mutate, 3500) : post<MutateResult>("/mutate", { problem_id, weak_skill }),
  divergence: (problem_id: string, wrong_code: string, failing_input?: string | null) =>
    USE_MOCKS
      ? later(mock.divergence, 1200)
      : post<DivergenceResult>("/divergence", { problem_id, wrong_code, failing_input: failing_input || undefined }),

  twin: (handle: string) => (USE_MOCKS ? later(mock.twin(handle)) : req<Twin>(`/twin/${enc(handle)}`)),
  predict: (handle: string, problemId: string) =>
    USE_MOCKS ? later({ p_solve: 0.48 }) : req<{ p_solve: number }>(`/twin/${enc(handle)}/predict/${enc(problemId)}`),
  skills: () => (USE_MOCKS ? later(mock.skills) : req<Skill[]>("/twin/skills")),
  // pure computation on the backend, no mock data yet
  forensics: (handle: string) =>
    USE_MOCKS
      ? Promise.reject(new ApiError("Contest forensics needs the real backend (no mock data).", 0))
      : req<ForensicsResponse>(`/forensics/${enc(handle)}`),

  draftNote: (handle: string, problem_id: string, code: string, redteam?: RedTeamResult | null) =>
    USE_MOCKS ? later(mock.newNote(problem_id), 900) : post<Note>("/notes/draft", { handle, problem_id, code, redteam: redteam || undefined }),
  saveNote: (handle: string, note: Note) =>
    USE_MOCKS ? later(note) : put<Note>(`/notes/${enc(note.note_id)}`, { handle, ...note }),
  notes: (handle: string, skill?: string, q?: string) => {
    if (USE_MOCKS) return later(mock.notes);
    const qs = new URLSearchParams();
    if (skill) qs.set("skill", skill);
    if (q) qs.set("q", q);
    return req<Note[]>(`/notes/${enc(handle)}${qs.size ? "?" + qs : ""}`);
  },

  genome: (handle: string) => (USE_MOCKS ? later(mock.genome) : req<Genome>(`/genome/${enc(handle)}`)),
  recordBug: (handle: string, problem_id: string, wrong_code: string, ac_code: string) =>
    USE_MOCKS
      ? later({ category: "overflow", description: "Sum kept in an int.", line: 7 })
      : post<{ category: string; description: string; line: number | null }>("/genome/record", { handle, problem_id, wrong_code, ac_code }),
  precheck: (handle: string, code: string) =>
    USE_MOCKS ? later(mock.precheck, 250) : post<{ warnings: LintWarning[] }>("/genome/precheck", { handle, code }),

  quiz: (handle: string, n = 5) =>
    USE_MOCKS ? later(mock.quiz) : req<{ questions: QuizQuestion[]; source?: string }>(`/quiz/${enc(handle)}?n=${n}`),
  answerQuiz: (handle: string, question: QuizQuestion, correct: boolean) =>
    USE_MOCKS ? later({ ok: true }, 100) : post<{ ok: boolean }>(`/quiz/${enc(handle)}/answer`, { question, correct }),

  today: (handle: string) => (USE_MOCKS ? later(mock.today) : req<Today>(`/revise/${enc(handle)}/today`)),
  review: (handle: string, item_id: string, grade: number) =>
    USE_MOCKS ? later({ next_due: Date.now() / 1000 + 86400 }, 150) : post<{ next_due: number }>(`/revise/${enc(handle)}/review`, { item_id, grade }),
  weekly: (handle: string) => (USE_MOCKS ? later(mock.weekly) : req<Weekly>(`/report/${enc(handle)}/weekly`)),

  company: () => (USE_MOCKS ? later(mock.company) : req<CompanyInsights>("/company/insights")),
};
