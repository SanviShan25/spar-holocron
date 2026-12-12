"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ErrorBox, Loading, Meter, PageHead, pct } from "@/components/ui";
import { api } from "@/lib/api";
import { useHandle } from "@/lib/handle";
import { useSkillNames } from "@/lib/skills";
import type { ProblemSummary } from "@/lib/types";

export default function ArenaList() {
  const { handle } = useHandle();
  const { name } = useSkillNames();
  const [list, setList] = useState<ProblemSummary[] | null>(null);
  const [odds, setOdds] = useState<Record<string, number>>({});
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.problems().then(setList).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!list) return;
    list.forEach((p) =>
      api.predict(handle, p.id).then((r) => setOdds((o) => ({ ...o, [p.id]: r.p_solve }))).catch(() => {}),
    );
  }, [list, handle]);

  return (
    <>
      <PageHead kicker="Arena" title="Pick a fight">
        Write a solution, then let the Red Team go after it. It reads your code, works out what you quietly
        assumed, and throws inputs at exactly those assumptions. You get the input that breaks it. Never the fix.
      </PageHead>
      <div className="px-8 py-6">
        <ErrorBox error={error} />
        {!list && !error && <Loading />}
        {list && (
          <table className="sheet">
            <thead>
              <tr>
                <th className="w-[36px]">#</th>
                <th>Problem</th>
                <th>Skills</th>
                <th className="w-[70px]">Rating</th>
                <th className="w-[160px]">Your odds</th>
              </tr>
            </thead>
            <tbody>
              {list.map((p, i) => (
                <tr key={p.id}>
                  <td className="num text-ink-3">{String(i + 1).padStart(2, "0")}</td>
                  <td>
                    <Link className="link text-[15px]" href={`/arena/${p.id}`}>
                      {p.title}
                    </Link>
                    <div className="text-[11px] text-ink-3 num">{p.id}</div>
                  </td>
                  <td>
                    <div className="flex flex-wrap gap-1">
                      {p.micro_skills.map((s) => (
                        <span key={s} className="tag">{name(s)}</span>
                      ))}
                    </div>
                  </td>
                  <td className="num">{p.rating ?? "-"}</td>
                  <td>
                    {odds[p.id] !== undefined ? (
                      <div className="flex items-center gap-2">
                        <span className="num w-9">{pct(odds[p.id])}</span>
                        <Meter value={odds[p.id]} tone={odds[p.id] < 0.5 ? "red" : "green"} />
                      </div>
                    ) : (
                      <span className="text-ink-3">&hellip;</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
