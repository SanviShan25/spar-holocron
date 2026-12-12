"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  LabelList,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, ErrorBox, SectionTitle, Skeleton } from "@/components/ui";
import * as api from "@/lib/api";
import { rememberHandle } from "@/lib/demo";
import type { ForensicsResponse } from "@/lib/types";

const C = {
  grid: "#232a38",
  tick: "#8b93a7",
  accent: "#8b7bff",
  ok: "#34d399",
  bad: "#f87171",
  warn: "#fbbf24",
  muted: "#5b6478",
};
const TICK = { fill: C.tick, fontSize: 11 };
const TOOLTIP = {
  cursor: { fill: "rgba(139,123,255,0.08)" },
  contentStyle: { background: "#181c26", border: "1px solid #232a38", borderRadius: 8, color: "#e7e9ef", fontSize: 12 },
};

const pct = (x: number | null | undefined) => (x == null ? null : Math.round(x * 100));
const pctLabel = (x: number | null | undefined) => (x == null ? "–" : `${Math.round(x * 100)}%`);

export default function ForensicsPage() {
  const params = useParams<{ handle: string }>();
  const handle = decodeURIComponent(params.handle);
  const [data, setData] = useState<ForensicsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    setData(null);
    try {
      const d = await api.forensics(handle);
      setData(d);
      rememberHandle(d.handle || handle);
    } catch (e) {
      setError(api.errorMessage(e));
    }
  }, [handle]);

  useEffect(() => {
    load();
  }, [load]);

  if (error) {
    return (
      <div className="mx-auto max-w-2xl space-y-4 pt-10">
        <h1 className="text-2xl font-bold">Contest forensics for {handle}</h1>
        <ErrorBox message={error} onRetry={load} />
        <Link href="/" className="text-sm text-accent hover:underline">
          ← Try a different handle
        </Link>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="space-y-6">
        <div>
          <div className="text-sm text-muted">Replaying every contest from Codeforces history…</div>
          <h1 className="mt-1 text-3xl font-bold">{handle}</h1>
        </div>
        <div className="grid gap-4 sm:grid-cols-4">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-20" />
          ))}
        </div>
        <div className="grid gap-6 lg:grid-cols-2">
          <Skeleton className="h-72" />
          <Skeleton className="h-72" />
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  const s = data.summary;
  const tp = data.time_pressure;

  if (s.contests === 0) {
    return (
      <div className="mx-auto max-w-2xl space-y-4 pt-10">
        <h1 className="text-2xl font-bold">Contest forensics for {data.handle}</h1>
        <Card className="p-5 text-sm text-muted">
          No rated contest participations found for this handle yet. Forensics only looks at submissions made
          during a live contest (not practice or virtual), so take part in a round and come back.
        </Card>
      </div>
    );
  }

  const bucketRows = data.by_bucket.map((b) => ({
    bucket: b.bucket,
    success: pct(b.success_rate),
    wa: pct(b.wa_rate),
    label: `${b.problems_solved}/${b.problems_attempted}`,
  }));
  const pressureRows = [
    { phase: "First 75% of contest", wa: pct(tp.early.wa_rate), n: `${tp.early.wrong}/${tp.early.attempts}` },
    { phase: "Last 25% of contest", wa: pct(tp.late.wa_rate), n: `${tp.late.wrong}/${tp.late.attempts}` },
  ];
  const trendRows = data.trend.contests.map((c, i) => ({
    i: `#${i + 1}`,
    name: c.name,
    date: new Date(c.start_time * 1000).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "2-digit" }),
    solved: c.solved,
    abandoned: c.abandoned,
    wa: pct(c.wa_rate),
  }));

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="text-sm text-muted">Contest forensics</div>
          <h1 className="mt-1 text-3xl font-bold">{data.handle}</h1>
          <p className="mt-1 max-w-2xl text-sm text-muted">
            Every submission from {s.contests} live contests, replayed: what you solved, how fast, how many wrong tries,
            and what you gave up on.
          </p>
        </div>
        <Link href={`/twin/${encodeURIComponent(data.handle)}`} className="text-sm text-accent hover:underline">
          ← Back to Solver Twin
        </Link>
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {[
          ["Contests", s.contests],
          ["Problems solved", `${s.problems_solved}/${s.problems_attempted}`],
          ["Wrong submissions", pctLabel(s.wa_rate)],
          ["Abandoned", s.abandoned],
        ].map(([label, value]) => (
          <Card key={String(label)} className="p-4">
            <div className="text-xs uppercase tracking-wider text-muted">{label}</div>
            <div className="mt-1 font-mono text-2xl font-semibold">{value}</div>
          </Card>
        ))}
      </div>

      <section>
        <SectionTitle>Evidence</SectionTitle>
        <ol className="space-y-2.5">
          {data.evidence.map((e, i) => (
            <li key={e.id} className="flex gap-3 rounded-lg border border-line bg-panel p-3.5 text-sm">
              <span className="grid h-6 w-6 shrink-0 place-items-center rounded-md bg-accent/15 font-mono text-xs text-accent">
                {i + 1}
              </span>
              <span className="leading-relaxed">{e.text}</span>
            </li>
          ))}
        </ol>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <SectionTitle>Success by problem rating</SectionTitle>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={bucketRows} margin={{ left: -14, right: 4, top: 16, bottom: 0 }} barCategoryGap="24%">
                <CartesianGrid vertical={false} stroke={C.grid} />
                <XAxis dataKey="bucket" tick={TICK} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} unit="%" tick={TICK} axisLine={false} tickLine={false} />
                <Tooltip {...TOOLTIP} formatter={(v) => `${v}%`} />
                <Legend wrapperStyle={{ fontSize: 12, color: C.tick }} />
                <Bar dataKey="success" name="Problems solved" fill={C.ok} radius={[4, 4, 0, 0]}>
                  <LabelList dataKey="label" position="top" fill={C.tick} fontSize={10} />
                </Bar>
                <Bar dataKey="wa" name="Submissions rejected" fill={C.bad} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <SectionTitle>Time pressure</SectionTitle>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={pressureRows} margin={{ left: -14, right: 4, top: 16, bottom: 0 }} barCategoryGap="35%">
                <CartesianGrid vertical={false} stroke={C.grid} />
                <XAxis dataKey="phase" tick={TICK} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} unit="%" tick={TICK} axisLine={false} tickLine={false} />
                <Tooltip {...TOOLTIP} formatter={(v) => [`${v}%`, "Submissions rejected"]} />
                <Bar dataKey="wa" name="Submissions rejected" radius={[4, 4, 0, 0]}>
                  {pressureRows.map((r, i) => (
                    <Cell key={r.phase} fill={i === 0 ? C.accent : C.warn} />
                  ))}
                  <LabelList dataKey="wa" position="top" formatter={(v) => (v == null ? "" : `${v}%`)} fill="#e7e9ef" fontSize={12} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-2 text-xs text-muted">
            Share of submissions rejected, before vs during the last quarter of each contest
            ({pressureRows[0].n} vs {pressureRows[1].n} wrong/total).
          </p>
        </Card>
      </div>

      <Card className="p-5">
        <SectionTitle>Last {trendRows.length} contests</SectionTitle>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={trendRows} margin={{ left: -14, right: -10, top: 8, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke={C.grid} />
              <XAxis dataKey="date" tick={TICK} axisLine={false} tickLine={false} />
              <YAxis yAxisId="n" allowDecimals={false} tick={TICK} axisLine={false} tickLine={false} />
              <YAxis yAxisId="p" orientation="right" domain={[0, 100]} unit="%" tick={TICK} axisLine={false} tickLine={false} />
              <Tooltip
                {...TOOLTIP}
                labelFormatter={(_, p) => (p?.[0]?.payload ? `${p[0].payload.name} (${p[0].payload.date})` : "")}
              />
              <Legend wrapperStyle={{ fontSize: 12, color: C.tick }} />
              <Bar yAxisId="n" dataKey="solved" name="Solved" stackId="p" fill={C.ok} />
              <Bar yAxisId="n" dataKey="abandoned" name="Abandoned" stackId="p" fill={C.muted} radius={[4, 4, 0, 0]} />
              <Line yAxisId="p" dataKey="wa" name="Rejected %" stroke={C.bad} strokeWidth={2} dot={{ r: 3 }} connectNulls />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <section>
        <SectionTitle>Contest by contest</SectionTitle>
        <Card className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase tracking-wider text-muted">
              <tr className="border-b border-line">
                <th className="px-4 py-2.5 font-medium">Contest</th>
                <th className="px-4 py-2.5 font-medium">Solve order (minute, wrong tries)</th>
                <th className="px-4 py-2.5 font-medium">Abandoned</th>
                <th className="px-4 py-2.5 text-right font-medium">Rejected</th>
              </tr>
            </thead>
            <tbody>
              {data.contests.slice(0, 15).map((c) => (
                <tr key={c.contest_id} className="border-b border-line/60 last:border-0">
                  <td className="px-4 py-2.5">
                    <a
                      href={`https://codeforces.com/contest/${c.contest_id}`}
                      target="_blank"
                      rel="noreferrer"
                      className="hover:text-accent"
                    >
                      {c.name}
                    </a>
                  </td>
                  <td className="px-4 py-2.5 font-mono text-xs">
                    {c.solve_order.length === 0 && <span className="text-muted">none</span>}
                    {c.solve_order.map((idx) => {
                      const p = c.problems.find((q) => q.index === idx)!;
                      return (
                        <span key={idx} className="mr-2 inline-block whitespace-nowrap">
                          <span className="text-ok">{idx}</span>
                          <span className="text-muted">
                            {" "}
                            {Math.round(p.time_to_ac_min ?? 0)}′{p.wrong_before_ac ? `, ${p.wrong_before_ac}✗` : ""}
                          </span>
                        </span>
                      );
                    })}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-xs text-bad">{c.abandoned.join(" ") || <span className="text-muted">–</span>}</td>
                  <td className="px-4 py-2.5 text-right font-mono text-xs">{pctLabel(c.wa_rate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </section>

      <p className="text-xs text-muted">
        Only live contest participations count (no practice or virtual). Compilation errors, skipped and partial-score
        submissions are ignored, and contests longer than 5 hours are left out.
      </p>
    </div>
  );
}
