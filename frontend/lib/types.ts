// Mirrors the API contract in CLAUDE.md, plus the additive fields the backend README lists.

export type ProblemSummary = { id: string; title: string; rating: number | null; micro_skills: string[] };
export type Problem = ProblemSummary & { statement: string };
export type Attempt = { name: string; code: string };

export type RunResult = { stdout: string; time_ms: number; verdict: "OK" | "TLE" | "RE" | "CE"; error?: string };

export type Assumption = {
  id: string; description: string; line: number | null;
  category: "boundary" | "overflow" | "ordering" | "reset" | "complexity" | "other";
  confirmed?: boolean;
};
export type RedTeamTest = {
  assumption_id: string; input: string; expected: string; got: string;
  verdict: "OK" | "WA" | "TLE" | "RE"; broke: boolean; source?: "llm" | "edge" | "stress"; input_truncated?: boolean;
  targets?: string; // the wrong belief this input is aimed at
};

// PS4 setter mode: POST /redteam/setter
export type SetterTest = {
  id: string; source: "llm" | "edge" | "stress"; targets: string; category?: string | null; found_on?: string | null;
  input: string; input_size: number; expected: string;
  results: Record<string, { verdict: string; killed: boolean }>;
  kills: number; unique_kills: string[]; suspect: boolean;
};
export type SetterCandidate = {
  name: string; is_ref: boolean; killed: boolean; killed_by: number;
  first_kill?: { test_id: string; source: string; targets: string };
  counterexample?: { test_id: string; input: string; expected: string; got: string; verdict: string };
};
export type SetterResult = {
  problem_id: string; title: string; candidates: { name: string; is_ref: boolean }[];
  tests: SetterTest[]; per_candidate: SetterCandidate[];
  kill_rate: number | null; killed: number; wrong_total: number; coverage_gap: string[];
  summary: { tests: number; by_source: Record<string, number>; useless_tests: number; suspect_tests: number; invalid_dropped: number };
  warnings: string[]; cached: boolean;
};
export type RedTeamResult = {
  assumptions: Assumption[]; tests: RedTeamTest[];
  summary?: { total: number; broken: number; invalid_dropped: number; stress_tests_run: number };
  warnings?: string[];
};

export type MutateResult = {
  variant_id: string; title: string; statement: string; skill_targeted: string;
  verified: { tests_run: number; passed: number }; status: "verified" | "rejected"; reason?: string;
};

export type DivergenceResult = {
  divergence_line: number | null; wrong_decision: string; question: string; failing_input?: string | null;
  source?: "offline";
};

export type Recommendation = { problem_id: string; name: string; rating: number; p_solve: number; micro_skills?: string[] };
export type Twin = {
  handle: string; skills: Record<string, number>; weakest: string[]; recommended: Recommendation[];
  skill_names?: Record<string, string>; evidence?: Record<string, number>;
  attempted?: number; solved?: number; source?: "seeded" | "codeforces";
};
export type Skill = { id: string; name: string; description: string; group: string };

export type Note = {
  note_id: string; problem_id: string; problem_title?: string; title: string; key_observation: string;
  mistake_fixed: string; complexity: string; skills: string[]; revise_question: string;
  created_at?: number; draft?: boolean;
};

export type GenomeEntry = { category: string; description: string; line: number | null; problem_id?: string; created_at?: number };
export type Genome = {
  categories: Record<string, number>; labels?: Record<string, string>; recent: GenomeEntry[]; top_warning: string | null;
};
export type LintWarning = { category: string; message: string; line: number | null; history?: number };

export type QuizQuestion = {
  id: string; type: string; code?: string; question: string; options: string[]; answer_index: number;
  explanation: string; category?: string;
};

export type ReviewItem = {
  item_id: string; type: "quiz" | "note" | "resolve"; ref_id: string; title: string;
  prompt?: string; answer?: string; question?: QuizQuestion;
};
export type Today = { items: ReviewItem[]; due_count?: number; next_due?: number | null };

export type Weekly = {
  summary: string; improved: string[]; still_weak: string[]; plan: string[];
  stats?: { bugs_this_week: number; bugs_last_week: number; notes_this_week: number; quiz_accuracy: number | null };
};

export type CompanyInsights = {
  org: string; cohort_size: number; period: string; note: string;
  categories: string[]; skills: string[]; heatmap: Record<string, Record<string, number>>;
  weekly: ({ week: string } & Record<string, number | string>)[]; top_insights: string[];
};

// contest forensics (B): GET /forensics/{handle}
export type ForensicsProblem = {
  index: string; name?: string; rating: number | null; bucket: string | null; solved: boolean;
  time_to_ac_s: number | null; time_to_ac_min: number | null; wrong_before_ac: number | null;
  wrong_attempts: number; first_attempt_min: number; attempts: number; solve_rank?: number;
};
export type ForensicsContest = {
  contest_id: number; name: string; start_time: number; duration_s: number; solve_order: string[];
  solved: number; attempted: number; abandoned: string[]; attempts: number; wrong_attempts: number;
  wa_rate: number | null; avg_time_to_ac_min: number | null; problems: ForensicsProblem[];
};
export type ForensicsBucket = {
  bucket: string; problems_attempted: number; problems_solved: number; success_rate: number | null;
  attempts: number; wrong_attempts: number; wa_rate: number | null;
};
export type ForensicsSide = { attempts: number; wrong: number; wa_rate: number | null };
export type ForensicsTrendPoint = {
  contest_id: number; name: string; start_time: number; solved: number; attempted: number;
  abandoned: number; wa_rate: number | null; avg_time_to_ac_min: number | null;
};
export type ForensicsEvidence = { id: string; text: string; numbers: Record<string, number | string | null> };
export type ForensicsResponse = {
  handle: string;
  summary: {
    contests: number; problems_attempted: number; problems_solved: number; success_rate: number | null;
    attempts: number; wrong_attempts: number; wa_rate: number | null; abandoned: number;
  };
  by_bucket: ForensicsBucket[];
  time_pressure: {
    cutoff_fraction: number; early: ForensicsSide; late: ForensicsSide;
    late_share_of_wrong: number | null; late_share_of_attempts: number | null;
  };
  trend: {
    contests: ForensicsTrendPoint[];
    first_half: { solved: number | null; wa_rate: number | null };
    second_half: { solved: number | null; wa_rate: number | null };
  };
  evidence: ForensicsEvidence[];
  contests: ForensicsContest[];
  definitions: Record<string, string>;
};

// accounts: POST /auth/signup|login|demo, GET /auth/me
export type User = { username: string; name: string; handle: string };
export type Session = { token: string; user: User };
