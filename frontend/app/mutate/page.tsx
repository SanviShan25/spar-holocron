"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import Markdown from "@/components/Markdown";
import { ErrorBox, PageHead } from "@/components/ui";
import { ApiError, api } from "@/lib/api";
import { useHandle } from "@/lib/handle";
import { useSkillNames } from "@/lib/skills";
import type { MutateResult, ProblemSummary } from "@/lib/types";

// shown when the hosted backend (DEMO_MODE=1) has no precomputed variant and answers 409
const PRECOMPUTED_NOTE =
  "Mutator: generating a verified new problem runs 1000 differential tests, so on the free hosting tier it is precomputed; see the demo video / run locally.";

const STEPS = [
  "writing a new statement aimed at the skill",
  "writing ref, brute force, generator and validator",
  "compiling ref and brute",
  "ref vs brute on 1000 random small inputs",
  "timing ref on max-size inputs",
];

export default function MutatePage() {
  return (
    <Suspense>
      <Mutator />
    </Suspense>
  );
}

function Mutator() {
  const params = useSearchParams();
  const { handle } = useHandle();
  const { skills, name } = useSkillNames();

  const [problems, setProblems] = useState<ProblemSummary[]>([]);
  const [base, setBase] = useState("");
  const [skill, setSkill] = useState(params.get("skill") ?? "");
  const [weakest, setWeakest] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [result, setResult] = useState<MutateResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    api.problems().then((ps) => {
      setProblems(ps);
      const wanted = params.get("skill");
      setBase((b) => b || ps.find((p) => wanted && p.micro_skills.includes(wanted))?.id || ps[0]?.id || "");
    }).catch((e) => setError(e.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    api.twin(handle).then((t) => {
      setWeakest(t.weakest);
      setSkill((s) => s || t.weakest[0] || "");
    }).catch(() => {});
  }, [handle]);

  // pick a base problem that already exercises the skill, if there is one
  const chooseSkill = (s: string) => {
    setSkill(s);
    const match = problems.find((p) => p.micro_skills.includes(s));
    if (match) setBase(match.id);
  };

  useEffect(() => () => { if (timer.current) clearInterval(timer.current); }, []);

  const generate = async () => {
    setBusy(true);
    setResult(null);
    setError(null);
    setNotice(null);
    setElapsed(0);
    const t0 = Date.now();
    timer.current = setInterval(() => setElapsed((Date.now() - t0) / 1000), 200);
    try {
      setResult(await api.mutate(base, skill));
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) setNotice(PRECOMPUTED_NOTE);
      else setError((e as Error).message);
    } finally {
      if (timer.current) clearInterval(timer.current);
      setBusy(false);
    }
  };

  // rough guess of where we are; the backend doesn't stream, so this is only a hint
  const step = Math.min(STEPS.length - 1, Math.floor(elapsed / 6));

  return (
    <>
      <PageHead kicker="Mutator" title="A problem built for your weak spot">
        The AI writes a brand new problem around one skill, together with a reference solution, a brute force,
        a test generator and a validator. It only reaches you if ref and brute agree on 1000 random inputs.
      </PageHead>

      <div className="px-8 py-6 grid grid-cols-1 xl:grid-cols-[320px_minmax(0,1fr)] gap-10">
        <aside>
          <label className="label block mb-1">Skill to train</label>
          <select className="input w-full mb-1" value={skill} onChange={(e) => chooseSkill(e.target.value)}>
            <option value="">choose...</option>
            {skills.map((s) => (
              <option key={s.id} value={s.id}>
                {weakest.includes(s.id) ? "● " : ""}{s.name}
              </option>
            ))}
          </select>
          <div className="text-[11px] text-ink-3 mb-4">● = one of your three weakest, from your twin</div>

          <label className="label block mb-1">Base problem (sets the difficulty)</label>
          <select className="input w-full mb-5" value={base} onChange={(e) => setBase(e.target.value)}>
            {problems.map((p) => (
              <option key={p.id} value={p.id}>{p.title} ({p.rating})</option>
            ))}
          </select>

          <button className="btn w-full" disabled={busy || !skill || !base} onClick={generate}>
            {busy ? "working..." : "Generate variant"}
          </button>

          {busy && (
            <ol className="mt-6">
              {STEPS.map((s, i) => (
                <li key={s} className={`flex gap-3 py-[5px] text-[13px] ${i > step ? "text-ink-3" : ""}`}>
                  <span className="num w-5">{i < step ? "✓" : i === step ? <span className="blink">&rsaquo;</span> : ""}</span>
                  {s}
                </li>
              ))}
              <li className="num text-[11px] text-ink-3 mt-2">{elapsed.toFixed(1)} s</li>
            </ol>
          )}
        </aside>

        <section className="min-w-0">
          <ErrorBox error={error} />
          {notice && (
            <div className="box-soft px-5 py-4 text-[13px] text-ink-2">
              <div className="label mb-1">precomputed on the hosted demo</div>
              {notice}
            </div>
          )}
          {!result && !busy && !error && !notice && (
            <div className="text-ink-3 border-[1.5px] border-dashed border-paper-3 p-10 text-center">
              Nothing generated yet. Usually takes 20 to 60 seconds with a live model, instant from the demo cache.
            </div>
          )}
          {result && <Variant r={result} name={name} />}
        </section>
      </div>
    </>
  );
}

function Variant({ r, name }: { r: MutateResult; name: (id: string) => string }) {
  const ok = r.status === "verified";
  return (
    <div>
      <div className={`flex items-center gap-6 border-[1.5px] ${ok ? "border-green" : "border-red"} p-4 mb-6`}>
        <TestGrid total={ok ? r.verified.tests_run : 100} passed={ok ? r.verified.passed : 0} failed={!ok} />
        <div className="flex-1">
          <div className={`num text-[26px] leading-none ${ok ? "text-green" : "text-red"}`}>
            {ok ? `${r.verified.passed}/${r.verified.tests_run}` : "rejected"}
          </div>
          <div className="text-[13px] mt-1">
            {ok
              ? "ref and brute force agree on every random input. Safe to practise on."
              : "The generated solutions disagreed even after one repair round, so we threw it away."}
          </div>
          {r.reason && <pre className="io mt-2 text-[11px]">{r.reason}</pre>}
          <div className="text-[12px] text-ink-2 mt-1">targets {name(r.skill_targeted)}</div>
        </div>
        {ok && (
          <Link className="btn" href={`/arena/${r.variant_id}`}>
            Solve it &rarr;
          </Link>
        )}
      </div>
      {ok && (
        <div className="max-w-[760px]">
          <Markdown>{r.statement}</Markdown>
        </div>
      )}
    </div>
  );
}

/** 100 cells, each one is 1% of the differential tests. Fills in once the result arrives. */
function TestGrid({ total, passed, failed }: { total: number; passed: number; failed: boolean }) {
  const [shown, setShown] = useState(0);
  const cells = 100;
  const filled = total ? Math.round((passed / total) * cells) : 0;
  useEffect(() => {
    let i = 0;
    const t = setInterval(() => {
      i += 4;
      setShown(Math.min(i, failed ? cells : filled));
      if (i >= cells) clearInterval(t);
    }, 20);
    return () => clearInterval(t);
  }, [filled, failed]);
  return (
    <div className="grid grid-cols-[repeat(20,6px)] gap-[2px] shrink-0">
      {Array.from({ length: cells }, (_, i) => (
        <div key={i} className={`h-[6px] ${i < shown ? (failed ? "bg-red" : "bg-green") : "bg-paper-3"}`} />
      ))}
    </div>
  );
}
