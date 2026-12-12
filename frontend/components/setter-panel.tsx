"use client";

import { Fragment, useState } from "react";
import { Empty, pct } from "@/components/ui";
import type { SetterResult, SetterTest } from "@/lib/types";

const SOURCE_LABEL: Record<string, string> = { llm: "targeted", edge: "edge", stress: "stress" };

/** PS4 test effectiveness: tests x candidate solutions, killed or survived. */
export function SetterPanel({
  result, busy, onRun,
}: { result: SetterResult | null; busy: boolean; onRun: (refresh: boolean) => void }) {
  const [open, setOpen] = useState<string | null>(null);

  if (busy)
    return (
      <div className="py-4">
        <div className="label blink">building the test set and running it against every candidate...</div>
        <div className="text-[12px] text-ink-3 mt-2">
          Red Team inputs for each wrong solution, edge cases at n = 1 and 2, and 200 shrunk stress tests per
          candidate, all checked against the validator and the brute force.
        </div>
      </div>
    );
  if (!result)
    return (
      <Empty>
        <div className="mb-3">
          Setter mode grades the <b className="text-ink">tests</b>, not the code: every test is run against every
          wrong solution in this problem and the reference. A good test set kills every wrong one and nothing else.
        </div>
        <button className="btn btn-red" onClick={() => onRun(false)}>Build the kill matrix</button>
      </Empty>
    );

  const wrong = result.candidates.filter((c) => !c.is_ref);
  const cols = [...wrong, ...result.candidates.filter((c) => c.is_ref)];
  const rate = result.kill_rate ?? 0;

  return (
    <div>
      {result.warnings.map((w) => (
        <div key={w} className="text-[12px] text-amber mb-2">{w}</div>
      ))}

      <div className="flex items-baseline gap-3 mb-4">
        <div className={`num text-[34px] leading-none ${rate === 1 ? "text-green" : "text-red"}`}>{pct(rate)}</div>
        <div className="text-[14px] flex-1">
          kill rate: {result.killed}/{result.wrong_total} wrong solutions caught by {result.summary.tests} tests
          <div className="text-[11px] text-ink-3">
            {result.summary.by_source.llm ?? 0} targeted · {result.summary.by_source.edge ?? 0} edge ·{" "}
            {result.summary.by_source.stress ?? 0} shrunk stress
            {result.summary.useless_tests > 0 && ` · ${result.summary.useless_tests} tests kill nothing`}
            {result.summary.invalid_dropped > 0 && ` · ${result.summary.invalid_dropped} invalid AI inputs thrown away`}
            {result.cached && " · from demo cache"}
          </div>
        </div>
        <button className="label link" onClick={() => onRun(true)}>re-run</button>
      </div>

      {result.coverage_gap.length > 0 ? (
        <div className="border-l-4 border-red bg-red-soft px-4 py-3 mb-4 text-[13px]">
          <b>Coverage gap:</b> no test kills {result.coverage_gap.map((n) => `${n}.cpp`).join(", ")}. This test set
          would let {result.coverage_gap.length > 1 ? "them" : "it"} pass.
        </div>
      ) : (
        <div className="border-l-4 border-green bg-green-soft px-4 py-3 mb-4 text-[13px]">
          No coverage gap: every wrong solution fails at least one test, and ref.cpp passes them all.
        </div>
      )}

      {/* the matrix */}
      <div className="overflow-x-auto mb-5">
        <table className="text-[12px] border-collapse w-full">
          <thead>
            <tr className="border-b-[1.5px] border-ink">
              <th className="text-left label py-1 pr-2">test</th>
              <th className="text-left label py-1 pr-2">what wrong belief it targets</th>
              {cols.map((c) => (
                <th key={c.name} className="label py-1 px-2 text-center whitespace-nowrap">
                  {c.name}{c.is_ref && " ✓"}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {result.tests.map((t) => (
              <Fragment key={t.id}>
                <tr
                  className={`border-b border-paper-3 cursor-pointer hover:bg-paper-2 ${t.suspect ? "opacity-50" : ""}`}
                  onClick={() => setOpen(open === t.id ? null : t.id)}
                >
                  <td className="py-[6px] pr-2 whitespace-nowrap align-top">
                    <span className="num">{t.id}</span>{" "}
                    <span className="tag">{SOURCE_LABEL[t.source] ?? t.source}</span>
                  </td>
                  <td className="py-[6px] pr-2 align-top">
                    {t.targets}
                    {t.unique_kills.length > 0 && (
                      <span className="text-[11px] text-red"> · only test that catches {t.unique_kills.join(", ")}</span>
                    )}
                    {t.suspect && <span className="text-[11px] text-amber"> · disagrees with ref, ignored</span>}
                  </td>
                  {cols.map((c) => (
                    <Cell key={c.name} t={t} name={c.name} isRef={c.is_ref} />
                  ))}
                </tr>
                {open === t.id && (
                  <tr className="border-b border-paper-3 bg-paper-2">
                    <td colSpan={2 + cols.length} className="px-3 py-2">
                      <div className="grid grid-cols-[1.4fr_1fr] gap-2">
                        <div>
                          <div className="label mb-[2px]">input ({t.input_size} tokens){t.found_on && ` · found on ${t.found_on}`}</div>
                          <pre className="io max-h-[160px] overflow-auto">{t.input}</pre>
                        </div>
                        <div>
                          <div className="label mb-[2px]">expected</div>
                          <pre className="io max-h-[160px] overflow-auto">{t.expected}</pre>
                        </div>
                      </div>
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
        <div className="text-[11px] text-ink-3 mt-1">Click a row for its input. Red = killed (WA/TLE/RE), · = survived.</div>
      </div>

      {/* per candidate */}
      <div className="label mb-2">Per candidate: first killing test and smallest counterexample</div>
      {result.per_candidate.map((c) => (
        <div key={c.name} className={`border-l-[3px] ${c.is_ref ? "border-green" : c.killed ? "border-red" : "border-amber"} pl-3 mb-4`}>
          <div className="flex items-center gap-2 mb-1">
            <span className="font-mono text-[13px] font-medium">{c.name}.cpp</span>
            {c.is_ref ? (
              <span className={`tag ${c.killed ? "tag-red" : "tag-green"}`}>{c.killed ? "ref failed!" : "reference, survives all"}</span>
            ) : c.killed ? (
              <span className="tag tag-red">killed by {c.killed_by} test{c.killed_by > 1 ? "s" : ""}</span>
            ) : (
              <span className="tag">survived everything: coverage gap</span>
            )}
            {c.first_kill && (
              <span className="text-[12px] text-ink-2 truncate">
                first kill <span className="num">{c.first_kill.test_id}</span> · {c.first_kill.targets}
              </span>
            )}
          </div>
          {c.counterexample && !c.is_ref && (
            <div className="grid grid-cols-[1.4fr_1fr_1fr] gap-2">
              <div>
                <div className="label mb-[2px]">smallest counterexample ({c.counterexample.test_id})</div>
                <pre className="io max-h-[120px] overflow-auto">{c.counterexample.input}</pre>
              </div>
              <div>
                <div className="label mb-[2px]">expected</div>
                <pre className="io max-h-[120px] overflow-auto">{c.counterexample.expected}</pre>
              </div>
              <div>
                <div className="label mb-[2px]">got · {c.counterexample.verdict}</div>
                <pre className="io text-red max-h-[120px] overflow-auto">
                  {c.counterexample.verdict === "TLE" ? "(time limit exceeded)" : c.counterexample.got || "(nothing)"}
                </pre>
              </div>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

function Cell({ t, name, isRef }: { t: SetterTest; name: string; isRef: boolean }) {
  const r = t.results[name];
  if (!r) return <td className="text-center text-ink-3">-</td>;
  if (!r.killed) return <td className="text-center text-ink-3 px-2">·</td>;
  return (
    <td className="text-center px-2">
      <span className={`tag ${isRef ? "" : "tag-red"} font-mono`}>{r.verdict}</span>
    </td>
  );
}
