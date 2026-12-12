"use client";

import Link from "next/link";
import { Empty, ErrorBox, Loading, PageHead } from "@/components/ui";
import { api } from "@/lib/api";
import { useHandle } from "@/lib/handle";
import { timeAgo } from "@/lib/skills";
import { useLoad } from "@/lib/useLoad";
import type { Genome, Weekly } from "@/lib/types";

export default function GenomePage() {
  const { handle } = useHandle();
  const { data: g, error } = useLoad<Genome>(() => api.genome(handle), handle);
  const { data: week } = useLoad<Weekly>(() => api.weekly(handle), handle);

  const total = g ? Object.values(g.categories).reduce((a, b) => a + b, 0) : 0;
  const rows = g ? Object.entries(g.categories).sort((a, b) => b[1] - a[1]) : [];
  const max = rows.length ? Math.max(1, rows[0][1]) : 1;
  const label = (c: string) => g?.labels?.[c] ?? c;

  return (
    <>
      <PageHead kicker="Bug genome" title="What you keep getting wrong">
        Every time you fix a bug the Red Team found, SPAR files it under one of nine categories. Patterns show up
        quickly. The <b>Check</b> button in the Arena uses this list to look for your usual mistakes.
      </PageHead>
      <div className="px-8 py-6">
        <ErrorBox error={error} />
        {!g && !error && <Loading />}
        {g && (
          <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-12">
            <section>
              {g.top_warning && (
                <div className="border-l-4 border-red pl-4 mb-6 text-[15px]">{g.top_warning}</div>
              )}
              <div className="flex items-baseline justify-between mb-2">
                <h2 className="text-[17px] font-semibold">By category</h2>
                <span className="label">{total} bugs logged</span>
              </div>
              {total === 0 && <Empty>Nothing yet. Fix something the Red Team broke and log it.</Empty>}
              {total > 0 &&
                rows.map(([c, n], i) => (
                  <div key={c} className="grid grid-cols-[180px_minmax(0,1fr)_32px] gap-3 items-center py-[6px]">
                    <div className={i === 0 && n ? "font-medium" : n ? "" : "text-ink-3"}>{label(c)}</div>
                    <div className="h-[14px] bg-paper-2">
                      <div className={`h-full ${i === 0 ? "bg-red" : "bg-ink"}`} style={{ width: `${(n / max) * 100}%` }} />
                    </div>
                    <div className="num text-right">{n}</div>
                  </div>
                ))}

              <h2 className="text-[17px] font-semibold mt-8 mb-2">Recent</h2>
              {g.recent.map((r, i) => (
                <div key={i} className="flex gap-3 py-2 border-b border-paper-3">
                  <span className="tag w-[120px] text-center truncate">{label(r.category)}</span>
                  <div className="flex-1">
                    <div>{r.description}</div>
                    <div className="text-[11px] text-ink-3">
                      {r.problem_id} {r.line ? `· line ${r.line}` : ""} · {timeAgo(r.created_at)}
                    </div>
                  </div>
                </div>
              ))}
            </section>

            <section>
              <div className="box p-6">
                <div className="label">weekly report</div>
                {!week && <Loading />}
                {week && (
                  <>
                    <p className="text-[18px] leading-snug mt-2 mb-5">{week.summary}</p>
                    {week.stats && (
                      <div className="flex gap-8 mb-6">
                        <Mini label="bugs this week" value={week.stats.bugs_this_week} prev={week.stats.bugs_last_week} lowerIsBetter />
                        <Mini label="notes" value={week.stats.notes_this_week} />
                        <Mini label="quiz accuracy" value={week.stats.quiz_accuracy === null ? "-" : `${week.stats.quiz_accuracy}%`} />
                      </div>
                    )}
                    <ListBlock title="Getting better" items={week.improved} tone="text-green" empty="Nothing dropped yet, give it a week." />
                    <ListBlock title="Still biting you" items={week.still_weak} tone="text-red" empty="Clean week." />
                    <div className="label mt-5 mb-2">plan for next week</div>
                    <ol className="list-decimal pl-5 space-y-1">
                      {week.plan.map((p) => <li key={p}>{p}</li>)}
                    </ol>
                    <div className="flex gap-2 mt-6">
                      <Link className="btn" href="/mutate">Open the Mutator</Link>
                      <Link className="btn btn-ghost" href="/revise">Revise now</Link>
                    </div>
                  </>
                )}
              </div>
            </section>
          </div>
        )}
      </div>
    </>
  );
}

function Mini({ label, value, prev, lowerIsBetter }: { label: string; value: number | string; prev?: number; lowerIsBetter?: boolean }) {
  let delta = null;
  if (typeof value === "number" && prev !== undefined) {
    const better = lowerIsBetter ? value < prev : value > prev;
    delta = <span className={`text-[12px] ${better ? "text-green" : value === prev ? "text-ink-3" : "text-red"}`}> was {prev}</span>;
  }
  return (
    <div>
      <div className="label">{label}</div>
      <div className="num text-[24px] leading-tight">{value}{delta}</div>
    </div>
  );
}

function ListBlock({ title, items, tone, empty }: { title: string; items: string[]; tone: string; empty: string }) {
  return (
    <div className="mb-3">
      <div className="label mb-1">{title}</div>
      {items.length === 0 ? (
        <div className="text-ink-3 text-[13px]">{empty}</div>
      ) : (
        items.map((x) => <div key={x} className={`text-[13px] ${tone}`}>{x}</div>)
      )}
    </div>
  );
}
