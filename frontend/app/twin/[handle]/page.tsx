"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { SkillGroups, TopicChart, TopicRadar } from "@/components/SkillMap";
import { Badge, Button, Card, ErrorBox, LinkButton, SectionTitle, Skeleton } from "@/components/ui";
import * as api from "@/lib/api";
import { rememberHandle, rememberWeakest } from "@/lib/demo";
import { skillInfo } from "@/lib/skills";
import SolveBadge from "@/components/SolveBadge";
import GenomeSection from "@/components/Genome";
import type { TwinResponse } from "@/lib/types";

function cfUrl(problemId: string): string | null {
  const m = /^(\d+)([A-Za-z]\d?)$/.exec(problemId);
  return m ? `https://codeforces.com/problemset/problem/${m[1]}/${m[2]}` : null;
}

function PredictBox({ handle }: { handle: string }) {
  const [id, setId] = useState("");
  const [state, setState] = useState<{ loading?: boolean; p?: number; err?: string }>({});
  const go = async (e: React.FormEvent) => {
    e.preventDefault();
    const pid = id.trim();
    if (!pid) return;
    setState({ loading: true });
    try {
      const r = await api.predict(handle, pid);
      setState({ p: r.p_solve });
    } catch (err) {
      setState({ err: api.errorMessage(err) });
    }
  };
  return (
    <form onSubmit={go} className="flex flex-wrap items-center gap-2">
      <input
        value={id}
        onChange={(e) => setId(e.target.value)}
        placeholder="e.g. 1520D"
        aria-label="Problem id"
        className="h-9 w-32 rounded-lg border border-line bg-panel-2 px-3 font-mono text-sm outline-none focus:border-accent"
      />
      <Button type="submit" variant="ghost" loading={state.loading} className="h-9">
        Predict solve chance
      </Button>
      {state.p !== undefined && <SolveBadge p={state.p} />}
      {state.err && <span className="text-sm text-warn">{state.err}</span>}
    </form>
  );
}

export default function TwinPage() {
  const { handle: raw } = useParams<{ handle: string }>();
  const handle = decodeURIComponent(raw);
  const [data, setData] = useState<TwinResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<"radar" | "bars">("radar");

  const load = useCallback(async () => {
    setError(null);
    setData(null);
    try {
      const d = await api.twin(handle);
      setData(d);
      rememberHandle(d.handle || handle);
      rememberWeakest(d.weakest);
    } catch (e) {
      setError(api.errorMessage(e));
    }
  }, [handle]);

  useEffect(() => {
    load();
  }, [load]);

  const info = useCallback((id: string) => skillInfo(id, data?.skill_info), [data]);
  const rows = useMemo(
    () =>
      data
        ? Object.entries(data.skills).map(([id, rating]) => ({
            id,
            rating: Math.round(rating),
            attempts: data.attempts?.[id] ?? 0,
            weak: data.weakest.includes(id),
            ...info(id),
          }))
        : [],
    [data, info],
  );

  if (error) {
    return (
      <div className="mx-auto max-w-2xl space-y-4 pt-10">
        <h1 className="text-2xl font-bold">Solver Twin for {handle}</h1>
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
          <div className="text-sm text-muted">Building the Solver Twin from Codeforces history…</div>
          <h1 className="mt-1 text-3xl font-bold">{handle}</h1>
        </div>
        <div className="grid gap-4 sm:grid-cols-4">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-20" />
          ))}
        </div>
        <div className="grid gap-6 lg:grid-cols-3">
          <Skeleton className="h-80 lg:col-span-2" />
          <Skeleton className="h-80" />
        </div>
      </div>
    );
  }

  const s = data.stats;
  const avg = rows.length ? Math.round(rows.reduce((a, r) => a + r.rating, 0) / rows.length) : 0;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="text-sm text-muted">Solver Twin</div>
          <h1 className="mt-1 text-3xl font-bold">{data.handle}</h1>
          <Link href={`/forensics/${encodeURIComponent(data.handle)}`} className="mt-1 inline-block text-sm text-accent hover:underline">
            Contest forensics: how you perform under contest pressure →
          </Link>
        </div>
        <PredictBox handle={data.handle} />
      </div>

      {(s?.low_data || data.note) && (
        <div className="rounded-lg border border-warn/40 bg-warn/5 px-4 py-3 text-sm text-warn">
          {data.note ?? "Only a few submissions so far, so these ratings are rough. They sharpen as you solve more."}
        </div>
      )}

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {[
          ["Problems attempted", s?.attempted ?? "–"],
          ["Solved", s?.solved ?? "–"],
          ["Micro-skills tracked", rows.length],
          ["Average skill rating", avg],
        ].map(([label, v]) => (
          <Card key={label as string} className="p-4">
            <div className="text-xs text-muted">{label}</div>
            <div className="mt-1 text-2xl font-semibold">{v}</div>
          </Card>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-5 lg:col-span-2">
          <SectionTitle
            right={
              <div className="flex rounded-lg border border-line p-0.5 text-xs">
                {(["radar", "bars"] as const).map((v) => (
                  <button
                    key={v}
                    onClick={() => setView(v)}
                    className={`rounded-md px-2.5 py-1 capitalize ${view === v ? "bg-panel-2 text-ink" : "text-muted hover:text-ink"}`}
                  >
                    {v}
                  </button>
                ))}
              </div>
            }
          >
            Mastery by topic
          </SectionTitle>
          {view === "radar" ? <TopicRadar rows={rows} /> : <TopicChart rows={rows} />}
          <p className="mt-2 text-xs text-muted">
            {view === "radar" ? "⚠ = topic contains one of your 5 weakest skills." : "Red = topic contains one of your 5 weakest skills."}
          </p>
        </Card>
        <Card className="p-5">
          <SectionTitle>Your 5 weakest micro-skills</SectionTitle>
          <ol className="space-y-3">
            {data.weakest.slice(0, 5).map((id, i) => (
              <li key={id} className="rounded-lg border border-line bg-panel-2 p-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="text-sm">
                    <span className="mr-2 text-muted">{i + 1}.</span>
                    {info(id).name}
                  </div>
                  <span className="font-mono text-xs text-bad">{Math.round(data.skills[id] ?? 0)}</span>
                </div>
                <LinkButton href={`/mutate?skill=${encodeURIComponent(id)}`} variant="coach" className="mt-3 w-full !py-1.5 text-xs">
                  Generate a problem that attacks this skill
                </LinkButton>
              </li>
            ))}
          </ol>
        </Card>
      </div>

      <Card className="p-5">
        <SectionTitle
          right={
            <span className="flex items-center gap-2 text-xs text-muted">
              <Badge tone="ok">55–70%</Badge> learning zone: where improvement is fastest
            </span>
          }
        >
          Recommended for you
        </SectionTitle>
        {data.recommended.length === 0 ? (
          <p className="text-sm text-muted">No recommendations yet. Solve a few more problems and check back.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-left text-xs uppercase tracking-wider text-muted">
                  <th className="py-2 pr-4 font-medium">Problem</th>
                  <th className="py-2 pr-4 font-medium">Rating</th>
                  <th className="py-2 pr-4 font-medium">Targets</th>
                  <th className="py-2 font-medium">Solve chance</th>
                </tr>
              </thead>
              <tbody>
                {data.recommended.map((r) => {
                  const url = cfUrl(r.problem_id);
                  return (
                    <tr key={r.problem_id} className="border-b border-line/60 last:border-0">
                      <td className="py-2.5 pr-4">
                        <span className="mr-2 font-mono text-xs text-muted">{r.problem_id}</span>
                        {url ? (
                          <a href={url} target="_blank" rel="noreferrer" className="hover:text-accent">
                            {r.name}
                          </a>
                        ) : (
                          <Link href={`/problem/${r.problem_id}`} className="hover:text-accent">
                            {r.name}
                          </Link>
                        )}
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-muted">{r.rating}</td>
                      <td className="py-2.5 pr-4">
                        <div className="flex flex-wrap gap-1">
                          {(r.micro_skills ?? []).slice(0, 2).map((sk) => (
                            <Badge key={sk} tone={data.weakest.includes(sk) ? "bad" : "neutral"} className="!font-normal">
                              {info(sk).name.split(":")[0]}
                            </Badge>
                          ))}
                        </div>
                      </td>
                      <td className="py-2.5">
                        <SolveBadge p={r.p_solve} />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <GenomeSection handle={data.handle} info={data.skill_info} />

      <Card className="p-5">
        <SectionTitle>Micro-skill mastery map</SectionTitle>
        <SkillGroups skills={data.skills} info={info} attempts={data.attempts} weakest={data.weakest} />
      </Card>

      <p className="text-xs text-muted">
        Model: Elo per micro-skill (start 1200, K = 32), first-attempt outcomes. Solve chance uses
        R<sub>eff</sub> = 0.5·min + 0.5·mean of the problem&apos;s skill ratings. A transparent baseline, not a black box.
        {s?.source === "cache" && " Served from cache because Codeforces could not be reached."}
      </p>
    </div>
  );
}
