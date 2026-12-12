"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { ErrorBox, Loading, PageHead } from "@/components/ui";
import { api } from "@/lib/api";
import { useLoad } from "@/lib/useLoad";
import type { ForensicsResponse } from "@/lib/types";

const pctOf = (x: number | null | undefined) => (x == null ? "–" : `${Math.round(x * 100)}%`);

export default function ForensicsPage() {
  const params = useParams<{ handle: string }>();
  const handle = decodeURIComponent(params.handle);
  const { data, error, reload } = useLoad<ForensicsResponse>(() => api.forensics(handle), handle);

  return (
    <>
      <PageHead kicker="Contest forensics" title={<>{handle}<span className="text-ink-3"> under pressure</span></>}>
        Every submission from your live contests, replayed: what you solved, in what order, how fast, how many
        wrong tries, and what you gave up on. Pure counting, no AI.{" "}
        <Link className="link" href="/">
          &larr; back to your twin
        </Link>
      </PageHead>

      <div className="px-8 py-6">
        <ErrorBox error={error} onRetry={reload} />
        {!data && !error && <Loading text="replaying your contests" />}
        {data && data.summary.contests === 0 && (
          <p className="text-ink-3 py-6">
            No live contest participations found for this handle. Forensics only reads submissions made during a
            contest (not practice or virtual).
          </p>
        )}
        {data && data.summary.contests > 0 && <Report data={data} />}
      </div>
    </>
  );
}

function Report({ data }: { data: ForensicsResponse }) {
  const s = data.summary;
  const tp = data.time_pressure;
  const trend = data.trend.contests;
  const maxSolved = Math.max(1, ...trend.map((c) => c.solved + c.abandoned));

  return (
    <>
      <div className="flex gap-10 pb-6 mb-6 border-b border-paper-3">
        <Stat label="Contests" value={s.contests} />
        <Stat label="Solved" value={`${s.problems_solved}/${s.problems_attempted}`} />
        <Stat label="Wrong submissions" value={pctOf(s.wa_rate)} />
        <Stat label="Abandoned" value={s.abandoned} />
      </div>

      <section className="mb-10">
        <h2 className="text-[17px] font-semibold mb-3">Evidence</h2>
        <ol>
          {data.evidence.map((e, i) => (
            <li key={e.id} className="flex items-start gap-4 py-3 border-b border-paper-3">
              <span className="num text-[22px] text-red w-6 leading-none">{i + 1}</span>
              <span className="flex-1">{e.text}</span>
            </li>
          ))}
        </ol>
      </section>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-10 mb-10">
        <section>
          <div className="flex items-baseline justify-between mb-3">
            <h2 className="text-[17px] font-semibold">Success by problem rating</h2>
            <Legend items={[["bg-green", "solved"], ["bg-red", "submissions rejected"]]} />
          </div>
          <BarFrame>
            {data.by_bucket.map((b) => (
              <Column key={b.bucket} label={b.bucket} sub={`${b.problems_solved}/${b.problems_attempted}`}>
                <Bar value={b.success_rate} tone="bg-green" />
                <Bar value={b.wa_rate} tone="bg-red" />
              </Column>
            ))}
          </BarFrame>
        </section>

        <section>
          <div className="flex items-baseline justify-between mb-3">
            <h2 className="text-[17px] font-semibold">Time pressure</h2>
            <span className="label">share of submissions rejected</span>
          </div>
          <BarFrame>
            <Column label="first 75% of contest" sub={`${tp.early.wrong}/${tp.early.attempts} wrong`}>
              <Bar value={tp.early.wa_rate} tone="bg-ink" wide />
            </Column>
            <Column label="last 25% of contest" sub={`${tp.late.wrong}/${tp.late.attempts} wrong`}>
              <Bar value={tp.late.wa_rate} tone="bg-red" wide />
            </Column>
          </BarFrame>
        </section>
      </div>

      <section className="mb-10">
        <div className="flex items-baseline justify-between mb-3">
          <h2 className="text-[17px] font-semibold">Last {trend.length} contests</h2>
          <Legend items={[["bg-green", "solved"], ["bg-paper-3", "abandoned"], ["text-red", "rejected"]]} />
        </div>
        <div className="flex items-end gap-2 h-[200px] border-b-[1.5px] border-ink">
          {trend.map((c) => (
            <div key={c.contest_id} className="flex-1 h-full flex flex-col justify-end items-center" title={c.name}>
              <span className="num text-[11px] text-red mb-1">{pctOf(c.wa_rate)}</span>
              <div className="w-full max-w-[56px] flex flex-col-reverse" style={{ height: `${((c.solved + c.abandoned) / maxSolved) * 80}%` }}>
                <div className="bg-green w-full" style={{ height: `${(c.solved / Math.max(1, c.solved + c.abandoned)) * 100}%` }} />
                <div className="bg-paper-3 w-full flex-1" />
              </div>
            </div>
          ))}
        </div>
        <div className="flex gap-2 mt-1">
          {trend.map((c) => (
            <div key={c.contest_id} className="flex-1 text-center">
              <div className="num text-[11px]">{c.solved}{c.abandoned ? `+${c.abandoned}` : ""}</div>
              <div className="text-[10px] text-ink-3">
                {new Date(c.start_time * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short" })}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="text-[17px] font-semibold mb-3">Contest by contest</h2>
        <table className="sheet">
          <thead>
            <tr>
              <th>Contest</th>
              <th>Solve order (minute, wrong tries)</th>
              <th className="w-[90px]">Abandoned</th>
              <th className="w-[80px]">Rejected</th>
            </tr>
          </thead>
          <tbody>
            {data.contests.slice(0, 15).map((c) => (
              <tr key={c.contest_id}>
                <td>
                  <a className="link" target="_blank" rel="noreferrer" href={`https://codeforces.com/contest/${c.contest_id}`}>
                    {c.name}
                  </a>
                </td>
                <td className="num text-[12px]">
                  {c.solve_order.length === 0 && <span className="text-ink-3">none</span>}
                  {c.solve_order.map((idx) => {
                    const p = c.problems.find((q) => q.index === idx);
                    return (
                      <span key={idx} className="mr-3 whitespace-nowrap inline-block">
                        <span className="text-green">{idx}</span>
                        <span className="text-ink-3">
                          {" "}
                          {Math.round(p?.time_to_ac_min ?? 0)}&prime;{p?.wrong_before_ac ? `, ${p.wrong_before_ac}✗` : ""}
                        </span>
                      </span>
                    );
                  })}
                </td>
                <td className="num text-[12px] text-red">{c.abandoned.join(" ") || <span className="text-ink-3">–</span>}</td>
                <td className="num text-[12px]">{pctOf(c.wa_rate)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <p className="mt-8 text-[12px] text-ink-2 max-w-[760px]">
        Only live contest participations count (no practice or virtual). Compilation errors, skipped and partial-score
        submissions are ignored, and contests longer than 5 hours are left out.
      </p>
    </>
  );
}

function Stat({ label, value }: { label: string; value: number | string }) {
  return (
    <div>
      <div className="label">{label}</div>
      <div className="num text-[28px] leading-tight">{value}</div>
    </div>
  );
}

function Legend({ items }: { items: [string, string][] }) {
  return (
    <span className="flex gap-3">
      {items.map(([cls, text]) => (
        <span key={text} className="label flex items-center gap-1.5">
          {cls.startsWith("text-") ? <span className={`${cls} num`}>%</span> : <span className={`inline-block w-2.5 h-2.5 ${cls}`} />}
          {text}
        </span>
      ))}
    </span>
  );
}

/** A 0-100% bar chart area with a baseline; children are Columns. */
function BarFrame({ children }: { children: React.ReactNode }) {
  return <div className="flex items-end gap-4 h-[220px] border-b-[1.5px] border-ink pt-4 mb-12">{children}</div>;
}

function Column({ label, sub, children }: { label: string; sub?: string; children: React.ReactNode }) {
  return (
    <div className="flex-1 h-full flex flex-col">
      <div className="flex-1 flex items-end justify-center gap-1.5">{children}</div>
      <div className="relative">
        <div className="absolute top-2 left-0 right-0 text-center">
          <div className="text-[12px]">{label}</div>
          {sub && <div className="num text-[11px] text-ink-3">{sub}</div>}
        </div>
      </div>
    </div>
  );
}

function Bar({ value, tone, wide }: { value: number | null; tone: string; wide?: boolean }) {
  const h = value == null ? 0 : Math.max(1, value * 100);
  return (
    <div className={`h-full flex flex-col justify-end items-center ${wide ? "w-[72px]" : "w-[28px]"}`}>
      <span className="num text-[11px] mb-1">{pctOf(value)}</span>
      <div className={`w-full ${tone}`} style={{ height: `${h * 0.85}%` }} />
    </div>
  );
}
