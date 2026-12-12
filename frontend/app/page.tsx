"use client";

import Link from "next/link";
import { ErrorBox, Loading, Meter, PageHead, pct } from "@/components/ui";
import { api } from "@/lib/api";
import { DEFAULT_HANDLE as DEMO_HANDLE, useHandle } from "@/lib/handle";
import { useSkillNames } from "@/lib/skills";
import { useLoad } from "@/lib/useLoad";
import type { Twin } from "@/lib/types";

const LO = 1000;
const HI = 1600;

export default function TwinPage() {
  const { handle, setHandle } = useHandle();
  const { skills, name } = useSkillNames();
  const { data: twin, error, reload: load } = useLoad<Twin>(() => api.twin(handle), handle);

  const group = (id: string) => skills.find((s) => s.id === id)?.group ?? "";
  const rows = twin ? Object.entries(twin.skills).sort((a, b) => a[1] - b[1]) : [];

  return (
    <>
      <PageHead kicker="Solver twin" title={<>{handle}<span className="text-ink-3">&apos;s twin</span></>}>
        One Elo rating per micro-skill, rebuilt from every problem you&apos;ve attempted on Codeforces.
        It predicts how likely you are to solve a problem before you open it.{" "}
        <Link className="link" href={`/forensics/${encodeURIComponent(handle)}`}>
          See how you play under contest pressure &rarr;
        </Link>
      </PageHead>

      <div className="px-8 py-6">
        <Tour onDemo={() => setHandle(DEMO_HANDLE)} />
        <ErrorBox error={error} onRetry={load} />
        {!twin && !error && <Loading text="reading your submissions" />}

        {twin && (
          <>
            <div className="flex gap-10 pb-6 mb-6 border-b border-paper-3">
              <Stat label="Problems attempted" value={twin.attempted ?? "?"} />
              <Stat label="Solved" value={twin.solved ?? "?"} />
              <Stat label="Skills with evidence" value={rows.length} />
              <div className="ml-auto self-end text-right">
                <div className="label">data</div>
                <div className="text-[13px]">
                  {twin.source === "seeded" ? "seeded demo history" : "live from Codeforces"}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)] gap-10">
              <section>
                <div className="flex items-baseline justify-between mb-3">
                  <h2 className="text-[17px] font-semibold">Skill ladder</h2>
                  <span className="label">weakest first &middot; tick = 1200 start</span>
                </div>
                <div>
                  {rows.map(([id, r]) => {
                    const weak = twin.weakest.includes(id);
                    return (
                      <div key={id} className="grid grid-cols-[minmax(0,1fr)_150px_44px] gap-3 items-center py-[7px] border-b border-paper-3">
                        <div className="min-w-0">
                          <div className={`truncate ${weak ? "text-red font-medium" : ""}`}>{name(id)}</div>
                          <div className="text-[11px] text-ink-3 truncate">
                            {group(id)}
                            {twin.evidence?.[id] ? ` · ${twin.evidence[id]} problems` : ""}
                          </div>
                        </div>
                        <div className="relative">
                          <Meter value={r - LO} max={HI - LO} tone={weak ? "red" : "ink"} />
                          <div className="absolute top-[-3px] h-[14px] w-px bg-ink-2" style={{ left: `${((1200 - LO) / (HI - LO)) * 100}%` }} />
                        </div>
                        <div className="num text-right">{r}</div>
                      </div>
                    );
                  })}
                </div>
              </section>

              <section>
                <h2 className="text-[17px] font-semibold mb-3">Where you&apos;re weakest</h2>
                <ol className="mb-8">
                  {twin.weakest.map((id, i) => (
                    <li key={id} className="flex items-center gap-4 py-3 border-b border-paper-3">
                      <span className="num text-[22px] text-red w-6">{i + 1}</span>
                      <div className="flex-1">
                        <div className="font-medium">{name(id)}</div>
                        <div className="text-[12px] text-ink-2">
                          {skills.find((s) => s.id === id)?.description}
                        </div>
                      </div>
                      <Link className="btn btn-ghost" href={`/mutate?skill=${id}`}>
                        train it
                      </Link>
                    </li>
                  ))}
                </ol>

                <div className="flex items-baseline justify-between mb-2">
                  <h2 className="text-[17px] font-semibold">Next problems</h2>
                  <span className="label">p(solve) 55&ndash;70%</span>
                </div>
                <p className="text-[12px] text-ink-2 mb-3">
                  Hard enough to teach you something, easy enough that you&apos;ll probably finish.
                </p>
                <table className="sheet">
                  <thead>
                    <tr>
                      <th>Problem</th>
                      <th className="w-[60px]">Rating</th>
                      <th className="w-[110px]">p(solve)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {twin.recommended.map((r) => (
                      <tr key={r.problem_id}>
                        <td>
                          <a
                            className="link"
                            target="_blank"
                            rel="noreferrer"
                            href={cfUrl(r.problem_id)}
                          >
                            {r.name}
                          </a>
                          <div className="text-[11px] text-ink-3">
                            {r.problem_id} · {(r.micro_skills ?? []).map(name).join(", ")}
                          </div>
                        </td>
                        <td className="num">{r.rating}</td>
                        <td>
                          <div className="flex items-center gap-2">
                            <span className="num w-9">{pct(r.p_solve)}</span>
                            <Meter value={r.p_solve} tone="green" />
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {twin.recommended.length === 0 && (
                  <p className="text-ink-3 py-4">Nothing in the 55&ndash;70% band right now. Go break something in the Arena.</p>
                )}
              </section>
            </div>

            <details className="mt-10 text-[12px] text-ink-2 max-w-[760px]">
              <summary className="label cursor-pointer">how the twin works</summary>
              <p className="mt-2">
                Every skill starts at 1200. For each problem you attempted (rated D, using skills S) we compute
                E = 1 / (1 + 10<sup>(D &minus; R)/400</sup>) and move each skill by 32 &times; (outcome &minus; E) / |S|.
                To predict a problem we blend your weakest relevant skill with the average:
                R<sub>eff</sub> = &frac12; min + &frac12; mean. One weak skill is enough to sink a problem, which matches
                how contests actually go.
              </p>
            </details>
          </>
        )}
      </div>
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

function cfUrl(pid: string) {
  const m = pid.match(/^(\d+)([A-Z]\d?)$/);
  return m ? `https://codeforces.com/problemset/problem/${m[1]}/${m[2]}` : "https://codeforces.com/problemset";
}

// Every step below is pre-computed on the server (backend/seed_cache), so each answers in seconds.
const TOUR: { title: string; what: string; href?: string; action?: string; demo?: boolean }[] = [
  { title: "Solver twin", what: "Elo per micro-skill for the seeded spar_demo history. This page.", action: "load spar_demo", demo: true },
  { title: "Red Team", what: "ksum with buggy_overflow.cpp loaded. Press Red Team: it finds the input that breaks it, never the fix.", href: "/arena/ksum?load=buggy_overflow" },
  { title: "Setter mode", what: "ksum: which tests kill which wrong solutions. Press run.", href: "/arena/ksum?tab=setter" },
  { title: "Mutator", what: "Generating a verified new problem runs 1000 differential tests, so on the free hosting tier it is precomputed; see the demo video / run locally.", href: "/mutate?skill=sk_two_pointers_monotonic" },
  { title: "Contest forensics", what: "tourist's live contests: success by rating, time pressure, trend.", href: "/forensics/tourist" },
  { title: "Bug genome", what: "What spar_demo keeps getting wrong, by category.", href: "/genome", demo: true },
];

function Tour({ onDemo }: { onDemo: () => void }) {
  return (
    <section className="box p-5 mb-8">
      <div className="flex items-baseline justify-between mb-3">
        <h2 className="text-[17px] font-semibold">Start here: 3-minute tour</h2>
        <span className="label">six steps</span>
      </div>
      <ol className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-x-8">
        {TOUR.map((t, i) => (
          <li key={t.title} className="flex gap-3 py-2.5 border-b border-paper-3">
            <span className="num text-[20px] text-red w-5 leading-none">{i + 1}</span>
            <div className="flex-1 min-w-0">
              {t.href ? (
                <Link className="link font-medium" href={t.href} onClick={t.demo ? onDemo : undefined}>
                  {t.title} &rarr;
                </Link>
              ) : (
                <button className="link font-medium text-left" onClick={onDemo}>
                  {t.title} &rarr; <span className="label">{t.action}</span>
                </button>
              )}
              <div className="text-[12px] text-ink-2">{t.what}</div>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
