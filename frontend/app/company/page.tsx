"use client";

import { useEffect, useState } from "react";
import { ErrorBox, Loading, PageHead } from "@/components/ui";
import { api } from "@/lib/api";
import { useSkillNames } from "@/lib/skills";
import type { CompanyInsights } from "@/lib/types";

const CAT_LABEL: Record<string, string> = {
  boundary: "Boundary", overflow: "Overflow", reset_multitest: "Multi-test reset", off_by_one: "Off by one",
  wrong_greedy: "Unproven greedy", complexity: "Too slow", uninitialized: "Uninitialised", io_format: "I/O format", other: "Other",
};

export default function CompanyPage() {
  const { name } = useSkillNames();
  const [data, setData] = useState<CompanyInsights | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [hover, setHover] = useState<{ c: string; s: string; v: number } | null>(null);

  useEffect(() => {
    api.company().then(setData).catch((e) => setError(e.message));
  }, []);

  const max = data ? Math.max(...data.categories.flatMap((c) => data.skills.map((s) => data.heatmap[c]?.[s] ?? 0)), 1) : 1;

  return (
    <>
      <PageHead kicker="Club view" title={data ? data.org : "Club view"}>
        The same bug genome, added up across a whole cohort. Coaches can see which mistakes the group keeps
        making and plan sessions around them. Aggregated only; no individual is visible here.
      </PageHead>
      <div className="px-8 py-6">
        <ErrorBox error={error} />
        {!data && !error && <Loading />}
        {data && (
          <>
            <div className="flex gap-10 mb-6 text-[13px]">
              <div><div className="label">cohort</div><div className="num text-[24px]">{data.cohort_size}</div></div>
              <div><div className="label">period</div><div className="text-[15px] mt-1">{data.period}</div></div>
              <div className="ml-auto max-w-[360px] text-[12px] text-ink-3 self-end">{data.note}</div>
            </div>

            <div className="flex items-baseline justify-between mb-2">
              <h2 className="text-[17px] font-semibold">Mistake &times; skill</h2>
              <span className="label h-4">
                {hover ? `${CAT_LABEL[hover.c] ?? hover.c} in ${name(hover.s)}: ${hover.v}` : "darker = more wrong answers"}
              </span>
            </div>
            <div className="overflow-x-auto scroll-thin mb-10">
              <table className="border-collapse">
                <thead>
                  <tr>
                    <th />
                    {data.skills.map((s) => (
                      <th key={s} className="h-[120px] w-[46px] align-bottom pb-2">
                        <div className="text-[11px] font-normal text-ink-2 whitespace-nowrap [writing-mode:vertical-rl] rotate-180 mx-auto">
                          {name(s)}
                        </div>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.categories.map((c) => (
                    <tr key={c}>
                      <td className="pr-4 py-[2px] text-[13px] whitespace-nowrap">{CAT_LABEL[c] ?? c}</td>
                      {data.skills.map((s) => {
                        const v = data.heatmap[c]?.[s] ?? 0;
                        const a = v / max;
                        return (
                          <td key={s} className="p-[2px]">
                            <div
                              className="w-[42px] h-[28px] flex items-center justify-center num text-[11px] cursor-default"
                              style={{
                                background: a > 0.55 ? `rgba(196,53,31,${0.35 + a * 0.6})` : `rgba(23,20,15,${0.04 + a * 0.5})`,
                                color: a > 0.45 ? "#f3efe6" : "#5d574c",
                              }}
                              onMouseEnter={() => setHover({ c, s, v })}
                              onMouseLeave={() => setHover(null)}
                            >
                              {v || ""}
                            </div>
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="grid grid-cols-1 xl:grid-cols-2 gap-10">
              <section>
                <h2 className="text-[17px] font-semibold mb-3">Week by week</h2>
                <table className="sheet">
                  <thead>
                    <tr>
                      <th>week</th>
                      {["overflow", "boundary", "reset_multitest", "wrong_greedy"].map((c) => <th key={c}>{CAT_LABEL[c]}</th>)}
                    </tr>
                  </thead>
                  <tbody>
                    {data.weekly.map((w) => (
                      <tr key={w.week as string}>
                        <td className="num">{w.week}</td>
                        {["overflow", "boundary", "reset_multitest", "wrong_greedy"].map((c) => (
                          <td key={c} className="num">{w[c]}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </section>
              <section>
                <h2 className="text-[17px] font-semibold mb-3">What stands out</h2>
                <ol className="space-y-4">
                  {data.top_insights.map((t, i) => (
                    <li key={t} className="flex gap-4">
                      <span className="num text-red text-[20px] leading-none">{i + 1}</span>
                      <span>{t}</span>
                    </li>
                  ))}
                </ol>
              </section>
            </div>
          </>
        )}
      </div>
    </>
  );
}
