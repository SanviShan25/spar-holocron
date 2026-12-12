"use client";

import { useState } from "react";
import { Empty, Loading, Verdict } from "@/components/ui";
import type { DivergenceResult, LintWarning, RedTeamResult, RedTeamTest, RunResult } from "@/lib/types";

const CATEGORY_LABEL: Record<string, string> = {
  boundary: "boundary",
  overflow: "overflow",
  ordering: "ordering",
  reset: "reset",
  complexity: "complexity",
  other: "other",
  reset_multitest: "multi-test",
  off_by_one: "off by one",
  wrong_greedy: "greedy",
  uninitialized: "uninitialised",
  io_format: "i/o",
};

const SOURCE_LABEL: Record<string, string> = {
  llm: "targeted",
  edge: "edge case",
  stress: "random stress, shrunk",
};

export function RedTeamPanel({ result, busy, onJump }: { result: RedTeamResult | null; busy: boolean; onJump: (l: number) => void }) {
  const [showPassing, setShowPassing] = useState(false);

  if (busy)
    return (
      <div className="py-4">
        <div className="label blink">reading your code for hidden assumptions...</div>
        <div className="text-[12px] text-ink-3 mt-2">
          then: generating targeted inputs, checking each one against the validator, running a brute force for the
          expected answer, and 200 random stress tests on top.
        </div>
      </div>
    );
  if (!result)
    return (
      <Empty>
        Hit <b className="text-ink">Red team it</b> when you think your code is right. If it is, nothing breaks.
      </Empty>
    );

  const broken = result.tests.filter((t) => t.broke);
  const passing = result.tests.filter((t) => !t.broke);
  const byId = Object.fromEntries(result.assumptions.map((a) => [a.id, a]));

  return (
    <div>
      {result.warnings?.map((w) => (
        <div key={w} className="text-[12px] text-amber mb-2">{w}</div>
      ))}

      <div className="flex items-baseline gap-3 mb-4">
        <div className={`num text-[34px] leading-none ${broken.length ? "text-red" : "text-green"}`}>
          {broken.length}/{result.tests.length}
        </div>
        <div className="text-[14px]">
          {broken.length
            ? `input${broken.length > 1 ? "s" : ""} broke your code`
            : "inputs thrown, none broke it. Nice."}
          {result.summary && (
            <div className="text-[11px] text-ink-3">
              plus {result.summary.stress_tests_run} random tests
              {result.summary.invalid_dropped > 0 && ` · ${result.summary.invalid_dropped} invalid AI inputs thrown away`}
            </div>
          )}
        </div>
      </div>

      {result.assumptions.length > 0 && (
        <div className="mb-5">
          <div className="label mb-1">What your code assumes</div>
          {result.assumptions.map((a) => (
            <div key={a.id} className="flex items-start gap-3 py-2 border-b border-paper-3">
              <span className={`tag ${a.confirmed ? "tag-red" : ""} w-[64px] text-center`}>
                {a.confirmed ? "broke" : "held"}
              </span>
              <div className="flex-1">{a.description}</div>
              <span className="tag">{CATEGORY_LABEL[a.category] ?? a.category}</span>
              {a.line && (
                <button className="num text-[12px] link w-[52px] text-right" onClick={() => onJump(a.line!)}>
                  line {a.line}
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {broken.length > 0 && (
        <div className="mb-4">
          <div className="label mb-2">Inputs that break it</div>
          {broken.map((t, i) => (
            <TestCard key={i} t={t} why={byId[t.assumption_id]?.description ?? t.targets} />
          ))}
        </div>
      )}

      {passing.length > 0 && (
        <button className="label link" onClick={() => setShowPassing((s) => !s)}>
          {showPassing ? "hide" : "show"} {passing.length} input{passing.length > 1 ? "s" : ""} it survived
        </button>
      )}
      {showPassing && (
        <div className="mt-2">
          {passing.map((t, i) => (
            <TestCard key={i} t={t} why={byId[t.assumption_id]?.description ?? t.targets} />
          ))}
        </div>
      )}

      {broken.length > 0 && (
        <p className="text-[12px] text-ink-3 mt-4">
          Stuck on why? Ask the coach. It won&apos;t tell you the fix either, but it will ask the right question.
        </p>
      )}
    </div>
  );
}

function TestCard({ t, why }: { t: RedTeamTest; why?: string }) {
  return (
    <div className={`border-l-[3px] ${t.broke ? "border-red" : "border-paper-3"} pl-3 mb-4`}>
      <div className="flex items-center gap-2 mb-1">
        <Verdict v={t.verdict} />
        <span className="text-[12px] text-ink-2">{SOURCE_LABEL[t.source ?? ""] ?? t.source}</span>
        {why && <span className="text-[12px] text-ink-3 truncate">&middot; {why}</span>}
      </div>
      <div className="grid grid-cols-[1.4fr_1fr_1fr] gap-2">
        <div>
          <div className="label mb-[2px]">input</div>
          <pre className="io">{t.input}</pre>
        </div>
        <div>
          <div className="label mb-[2px]">expected</div>
          <pre className="io">{t.expected}</pre>
        </div>
        <div>
          <div className="label mb-[2px]">yours</div>
          <pre className={`io ${t.broke ? "text-red" : ""}`}>
            {t.verdict === "TLE" ? "(time limit exceeded)" : t.got || "(nothing)"}
          </pre>
        </div>
      </div>
    </div>
  );
}

export function CoachPanel({ result, busy, onJump }: { result: DivergenceResult | null; busy: boolean; onJump: (l: number) => void }) {
  if (busy) return <div className="label blink py-4">tracing the failing input through your code...</div>;
  if (!result)
    return (
      <Empty>
        The coach finds the one line where your reasoning went off track and asks you a single question about it.
        No code, no answer.
      </Empty>
    );
  return (
    <div className="max-w-[640px]">
      <div className="flex items-baseline gap-3 mb-3">
        <span className="label">where it went wrong</span>
        {result.divergence_line ? (
          <button className="num link text-red" onClick={() => onJump(result.divergence_line!)}>
            line {result.divergence_line}
          </button>
        ) : (
          <span className="text-ink-3 text-[12px]">no single line</span>
        )}
      </div>
      <p className="text-ink-2 mb-5">{result.wrong_decision}</p>
      {result.source === "offline" && (
        <p className="text-[11px] text-amber -mt-3 mb-4">AI coach unreachable; this hint comes from SPAR&apos;s built-in pattern rules.</p>
      )}
      <div className="border-l-4 border-ink pl-4">
        <div className="label mb-1">think about this</div>
        <p className="text-[20px] leading-snug font-medium tracking-[-0.01em]">{result.question}</p>
      </div>
      {result.failing_input && (
        <div className="mt-5">
          <div className="label mb-1">on this input</div>
          <pre className="io">{result.failing_input}</pre>
        </div>
      )}
    </div>
  );
}

export function RunPanel({
  stdin, setStdin, result, busy, onRun,
}: { stdin: string; setStdin: (s: string) => void; result: RunResult | null; busy: boolean; onRun: () => void }) {
  return (
    <div className="grid grid-cols-2 gap-4">
      <div>
        <div className="flex items-center justify-between mb-1">
          <span className="label">stdin</span>
          <button className="label link" onClick={onRun} disabled={busy}>run &rarr;</button>
        </div>
        <textarea className="input w-full h-[150px] text-[12px]" value={stdin} onChange={(e) => setStdin(e.target.value)} spellCheck={false} />
      </div>
      <div>
        <div className="flex items-center gap-2 mb-1">
          <span className="label">stdout</span>
          {result && <Verdict v={result.verdict} />}
          {result && <span className="num text-[11px] text-ink-3">{result.time_ms} ms</span>}
        </div>
        {busy ? (
          <Loading text="compiling" />
        ) : result ? (
          <>
            <pre className="io min-h-[60px]">{result.stdout || "(no output)"}</pre>
            {result.error && <pre className="io mt-2 text-red">{result.error}</pre>}
          </>
        ) : (
          <Empty>g++ -std=c++17 -O2, 2 second limit.</Empty>
        )}
      </div>
    </div>
  );
}

export function LintPanel({ warnings, busy, onJump }: { warnings: LintWarning[] | null; busy: boolean; onJump: (l: number) => void }) {
  if (busy) return <Loading text="checking against your bug history" />;
  if (!warnings)
    return <Empty>A quick check for the mistakes <i>you</i> tend to make, based on your bug genome. Runs nothing.</Empty>;
  if (!warnings.length) return <Empty>Nothing from your usual list. That doesn&apos;t mean it&apos;s correct; red team it.</Empty>;
  return (
    <div>
      {warnings.map((w, i) => (
        <div key={i} className="flex items-start gap-3 py-2 border-b border-paper-3">
          <span className={`tag ${w.history ? "tag-red" : ""}`}>{CATEGORY_LABEL[w.category] ?? w.category}</span>
          <div className="flex-1">{withCode(w.message)}</div>
          {w.line && (
            <button className="num text-[12px] link" onClick={() => onJump(w.line!)}>line {w.line}</button>
          )}
        </div>
      ))}
    </div>
  );
}

/** `name` in a message -> monospace, without pulling in a markdown renderer for one line */
function withCode(text: string) {
  return text.split(/(`[^`]+`)/).map((part, i) =>
    part.startsWith("`") ? <code key={i} className="font-mono text-[12.5px] bg-paper-2 px-1">{part.slice(1, -1)}</code> : part,
  );
}
