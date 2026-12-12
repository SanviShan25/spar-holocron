// Typed client for every endpoint in the SPAR API contract.
// NEXT_PUBLIC_USE_MOCKS=1 serves realistic data from lib/mocks.ts instead.
import * as M from "./mocks";
import type {
  CompanyInsights,
  DemoCode,
  DivergenceResponse,
  ForensicsResponse,
  GenomeResponse,
  MutateResponse,
  PredictResponse,
  ProblemDetail,
  ProblemSummary,
  RedTeamResponse,
  RunResponse,
  TwinResponse,
} from "./types";

export const USE_MOCKS = process.env.NEXT_PUBLIC_USE_MOCKS === "1";
/** NEXT_PUBLIC_FALLBACK=1: if the backend is down or errors mid-demo, show labeled sample data instead. */
export const FALLBACK = process.env.NEXT_PUBLIC_FALLBACK === "1";
export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  constructor(message: string, status = 0) {
    super(message);
    this.status = status;
  }
}

/** Turn whatever the backend sent into one friendly sentence. */
function detailOf(body: unknown, status: number): string {
  if (body && typeof body === "object" && "detail" in body) {
    const d = (body as { detail: unknown }).detail;
    if (typeof d === "string") return d;
    if (Array.isArray(d)) return "The request was not in the shape the server expected.";
  }
  if (status === 404) return "Not found.";
  if (status >= 500) return "The server hit a problem. Try again in a moment.";
  return `Request failed (${status}).`;
}

async function request<T>(path: string, init: RequestInit & { timeoutMs?: number } = {}): Promise<T> {
  const { timeoutMs = 60_000, ...rest } = init;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...rest,
      signal: ctrl.signal,
      headers: { "Content-Type": "application/json", ...(rest.headers || {}) },
    });
  } catch (e) {
    clearTimeout(timer);
    if ((e as Error).name === "AbortError") {
      throw new ApiError("This is taking longer than expected. Please try again.", 408);
    }
    throw new ApiError(`Can't reach the SPAR backend at ${API_URL}. Is it running?`, 0);
  }
  clearTimeout(timer);
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    /* empty or non-JSON body */
  }
  if (!res.ok) throw new ApiError(detailOf(body, res.status), res.status);
  return body as T;
}

const post = <T>(path: string, data: unknown, timeoutMs?: number) =>
  request<T>(path, { method: "POST", body: JSON.stringify(data), timeoutMs });

export const FALLBACK_EVENT = "spar:fallback";

/** Network failure, timeout or server error: the cases where sample data is a reasonable stand-in. */
function isOutage(e: unknown): boolean {
  return e instanceof ApiError && (e.status === 0 || e.status === 408 || e.status >= 500);
}

async function withFallback<T>(real: Promise<T>, sample: () => T, feature: string): Promise<T> {
  try {
    return await real;
  } catch (e) {
    if (!FALLBACK || !isOutage(e)) throw e;
    try {
      const value = sample();
      if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent(FALLBACK_EVENT, { detail: feature }));
      }
      return value;
    } catch {
      throw e;
    }
  }
}

const mock = async <T>(value: T | (() => T), ms = 500): Promise<T> => {
  await M.sleep(ms);
  return typeof value === "function" ? (value as () => T)() : value;
};

// ------------------------------------------------------------------ engine

export function run(code: string, input: string): Promise<RunResponse> {
  if (USE_MOCKS) return mock(() => M.mockRun(code, input), 600);
  return withFallback(post<RunResponse>("/run", { code, input }, 30_000), () => M.mockRun(code, input), "Run");
}

export function redTeam(problem_id: string, code: string): Promise<RedTeamResponse> {
  if (USE_MOCKS) return mock(() => M.mockRedTeam(problem_id, code), 2200);
  return withFallback(post<RedTeamResponse>("/redteam", { problem_id, code }, 180_000), () => M.mockRedTeam(problem_id, code), "Red Team");
}

export function mutate(problem_id: string, weak_skill: string): Promise<MutateResponse> {
  if (USE_MOCKS) return mock(() => M.mockMutate(problem_id, weak_skill), 4500);
  return withFallback(post<MutateResponse>("/mutate", { problem_id, weak_skill }, 300_000), () => M.mockMutate(problem_id, weak_skill), "Mutator");
}

export function divergence(problem_id: string, wrong_code: string): Promise<DivergenceResponse> {
  if (USE_MOCKS) return mock(() => M.mockDivergence(problem_id, wrong_code), 1800);
  return withFallback(post<DivergenceResponse>("/divergence", { problem_id, wrong_code }, 120_000), () => M.mockDivergence(problem_id, wrong_code), "Divergence Coach");
}

// ------------------------------------------------------------------ twin

export function twin(handle: string): Promise<TwinResponse> {
  if (USE_MOCKS) return mock(() => M.mockTwin(handle), 900);
  return withFallback(request<TwinResponse>(`/twin/${encodeURIComponent(handle)}`, { timeoutMs: 90_000 }), () => M.mockTwin(handle), "Solver Twin");
}

export function predict(handle: string, problem_id: string): Promise<PredictResponse> {
  if (USE_MOCKS) return mock(() => M.mockPredict(handle, problem_id), 300);
  return request<PredictResponse>(
    `/twin/${encodeURIComponent(handle)}/predict/${encodeURIComponent(problem_id)}`,
    { timeoutMs: 60_000 },
  );
}

export function genome(handle: string): Promise<GenomeResponse> {
  if (USE_MOCKS) return mock(() => M.mockGenome(handle), 700);
  return withFallback(request<GenomeResponse>(`/twin/${encodeURIComponent(handle)}/genome`, { timeoutMs: 90_000 }), () => M.mockGenome(handle), "Bug Genome");
}

// ------------------------------------------------------------------ forensics

/** Contest forensics: pure computation on the backend, no mock data. */
export function forensics(handle: string): Promise<ForensicsResponse> {
  return request<ForensicsResponse>(`/forensics/${encodeURIComponent(handle)}`, { timeoutMs: 90_000 });
}

// ------------------------------------------------------------------ problems

export function problems(): Promise<ProblemSummary[]> {
  if (USE_MOCKS) return mock(() => M.mockProblems(), 300);
  return withFallback(request<ProblemSummary[]>("/problems"), () => M.mockProblems(), "Problems");
}

export function problem(id: string): Promise<ProblemDetail> {
  if (USE_MOCKS) {
    return mock(() => {
      const p = M.mockProblem(id);
      if (!p) throw new ApiError(`Problem "${id}" was not found.`, 404);
      return p;
    }, 300);
  }
  const real = request<ProblemDetail>(`/problems/${encodeURIComponent(id)}`);
  return withFallback(real, () => {
    const p = M.mockProblem(id);
    if (!p) throw new Error("no sample");
    return p;
  }, "Problem").catch((e) => {
    if (e instanceof ApiError && e.status === 404) {
      throw new ApiError(`Problem "${id}" isn't available yet. Pick another one from the Mutator page.`, 404);
    }
    throw e;
  });
}

export function companyInsights(): Promise<CompanyInsights> {
  if (USE_MOCKS) return mock(M.MOCK_COMPANY, 500);
  return withFallback(request<CompanyInsights>("/company/insights"), () => M.MOCK_COMPANY, "Company insights");
}

/**
 * Buggy demo solutions (buggy_*.cpp, wrong_*.cpp) for a problem.
 * Served by this Next.js app from /demo/problems/<id>/, so it needs no backend endpoint.
 */
export async function demoCode(problem_id: string): Promise<DemoCode[]> {
  if (USE_MOCKS) return mock(M.MOCK_DEMO_CODE[problem_id] ?? [], 150);
  try {
    const res = await fetch(`/api/demo-code/${encodeURIComponent(problem_id)}`);
    const files = res.ok ? ((await res.json()) as DemoCode[]) : [];
    if (files.length === 0 && FALLBACK) return M.MOCK_DEMO_CODE[problem_id] ?? [];
    return files;
  } catch {
    return FALLBACK ? M.MOCK_DEMO_CODE[problem_id] ?? [] : [];
  }
}

export function errorMessage(e: unknown): string {
  if (e instanceof ApiError) return e.message;
  if (e instanceof Error) return e.message;
  return "Something went wrong.";
}
