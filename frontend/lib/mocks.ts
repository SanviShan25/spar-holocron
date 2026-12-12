// Mock mode (NEXT_PUBLIC_USE_MOCKS=1). mock-data.json is a dump of real backend responses for
// the spar_demo handle, so the UI looks the same with or without the backend running.
import data from "./mock-data.json";
import type {
  Attempt, CompanyInsights, DivergenceResult, Genome, LintWarning, MutateResult, Note, Problem,
  ProblemSummary, QuizQuestion, RedTeamResult, RunResult, Skill, Today, Twin, Weekly,
} from "./types";

const d = data as unknown as {
  problems: ProblemSummary[];
  problem: Record<string, Problem>;
  attempts: Record<string, Attempt[]>;
  twin: Twin;
  skills: Skill[];
  notes: Note[];
  genome: Genome;
  quiz: { questions: QuizQuestion[]; source?: string };
  today: Today;
  weekly: Weekly;
  company: CompanyInsights;
  precheck: { warnings: LintWarning[] };
  run: RunResult;
  redteam: RedTeamResult;
  divergence: DivergenceResult;
  mutate: MutateResult;
};

export const problems = d.problems;
export const problem = (id: string): Problem => d.problem[id] ?? d.problem[d.problems[0].id];
export const attempts = (id: string): Attempt[] => d.attempts[id] ?? [];
export const twin = (handle: string): Twin => ({ ...d.twin, handle });
export const skills = d.skills;
export const notes = d.notes;
export const genome = d.genome;
export const quiz = d.quiz;
export const today = d.today;
export const weekly = d.weekly;
export const company = d.company;
export const precheck = d.precheck;
export const run = d.run;
export const redteam = d.redteam;
export const divergence = d.divergence;
export const mutate = d.mutate;

export const newNote = (problem_id: string): Note => ({
  note_id: "note_mock" + Math.floor(Math.random() * 1e6),
  problem_id,
  problem_title: problem(problem_id).title,
  title: problem(problem_id).title,
  key_observation: "A stretch l..r sums to k exactly when pre[r] - pre[l-1] = k.",
  mistake_fixed: "Earlier version kept the prefix sum in an int.",
  complexity: "O(n log n) time, O(n) memory",
  skills: problem(problem_id).micro_skills,
  revise_question: "Why does a sliding window fail here?",
  draft: true,
});
