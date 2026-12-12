"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import CodeEditor, { type Mark } from "@/components/CodeEditor";
import Markdown from "@/components/Markdown";
import { CoachPanel, LintPanel, RedTeamPanel, RunPanel } from "@/components/arena-panels";
import { SetterPanel } from "@/components/setter-panel";
import { ErrorBox, Loading, pct } from "@/components/ui";
import { api } from "@/lib/api";
import { useHandle } from "@/lib/handle";
import { useSkillNames } from "@/lib/skills";
import type { Attempt, DivergenceResult, LintWarning, Problem, RedTeamResult, RunResult, SetterResult } from "@/lib/types";

type Tab = "redteam" | "coach" | "run" | "lint" | "setter";

const STARTER = `#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    return 0;
}
`;

export default function ArenaPage() {
  const { id } = useParams<{ id: string }>();
  const { handle } = useHandle();
  const { name } = useSkillNames();

  const [problem, setProblem] = useState<Problem | null>(null);
  const [attempts, setAttempts] = useState<Attempt[]>([]);
  const [odds, setOdds] = useState<number | null>(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);

  const [tab, setTab] = useState<Tab>("redteam");
  const [busy, setBusy] = useState<Tab | null>(null);
  const [panelError, setPanelError] = useState<string | null>(null);

  const [redteam, setRedteam] = useState<RedTeamResult | null>(null);
  const [coach, setCoach] = useState<DivergenceResult | null>(null);
  const [run, setRun] = useState<RunResult | null>(null);
  const [stdin, setStdin] = useState("");
  const [lint, setLint] = useState<LintWarning[] | null>(null);
  const [setter, setSetter] = useState<SetterResult | null>(null);
  const [reveal, setReveal] = useState<{ line: number; n: number } | null>(null);

  // the last version of the code that the Red Team broke; once a later version survives we can
  // offer to log the pair to the bug genome and draft a note
  const [brokenCode, setBrokenCode] = useState<string | null>(null);
  const [survived, setSurvived] = useState(false);
  const [logged, setLogged] = useState<string | null>(null);

  const storageKey = `spar.code.${id}`;

  useEffect(() => {
    Promise.all([api.problem(id), api.attempts(id)])
      .then(([p, a]) => {
        setProblem(p);
        setAttempts(a);
        // deep links from the home page tour: ?load=<attempt name> and ?tab=setter
        const q = new URLSearchParams(window.location.search);
        const preset = a.find((x) => x.name === q.get("load"));
        if (preset) window.localStorage.setItem(storageKey, preset.code);
        setCode(preset?.code || window.localStorage.getItem(storageKey) || STARTER);
        if (q.get("tab") === "setter") setTab("setter");
        const ex = p.statement.match(/Input\s*\n```\n([\s\S]*?)```/);
        if (ex) setStdin(ex[1]);
      })
      .catch((e) => setError(e.message));
  }, [id, storageKey]);

  useEffect(() => {
    api.predict(handle, id).then((r) => setOdds(r.p_solve)).catch(() => setOdds(null));
  }, [handle, id]);

  const edit = (v: string) => {
    setCode(v);
    window.localStorage.setItem(storageKey, v);
  };

  const loadAttempt = (nameOrStarter: string) => {
    const a = attempts.find((x) => x.name === nameOrStarter);
    edit(a ? a.code : STARTER);
    setRedteam(null);
    setCoach(null);
    setLint(null);
    setBrokenCode(null);
    setSurvived(false);
    setLogged(null);
  };

  const go = useCallback(
    async (which: Tab) => {
      setTab(which);
      setBusy(which);
      setPanelError(null);
      try {
        if (which === "redteam") {
          setCoach(null);
          const r = await api.redteam(id, code);
          setRedteam(r);
          // the notes page uses this to say what the Red Team caught
          window.sessionStorage.setItem(`spar.redteam.${id}`, JSON.stringify(r));
          const broken = r.tests.some((t) => t.broke);
          if (broken) {
            setBrokenCode(code);
            setSurvived(false);
          } else {
            setSurvived(true);
          }
        } else if (which === "coach") {
          // same rule as the backend's pick_failing_input, so the demo cache keys match
          const failing = redteam?.tests.find((t) => t.broke && !t.input_truncated)?.input ?? null;
          setCoach(await api.divergence(id, code, failing));
        } else if (which === "run") {
          setRun(await api.run(code, stdin));
        } else if (which === "lint") {
          setLint((await api.precheck(handle, code)).warnings);
        }
      } catch (e) {
        setPanelError((e as Error).message);
      } finally {
        setBusy(null);
      }
    },
    [id, code, stdin, handle, redteam],
  );

  // setter mode grades the problem's test set, so it doesn't depend on the code in the editor
  const runSetter = async (refresh: boolean) => {
    setTab("setter");
    setBusy("setter");
    setPanelError(null);
    try {
      setSetter(await api.setter(id, refresh));
    } catch (e) {
      setPanelError((e as Error).message);
    } finally {
      setBusy(null);
    }
  };

  const logFix = async () => {
    if (!brokenCode) return;
    try {
      const r = await api.recordBug(handle, id, brokenCode, code);
      setLogged(r.description);
    } catch (e) {
      setPanelError((e as Error).message);
    }
  };

  const marks = useMemo<Mark[]>(() => {
    const m: Mark[] = [];
    redteam?.assumptions.forEach((a) => a.line && m.push({ line: a.line, kind: "assumption", note: a.description }));
    if (coach?.divergence_line) m.push({ line: coach.divergence_line, kind: "divergence", note: coach.wrong_decision });
    return m;
  }, [redteam, coach]);

  const jump = (line: number) => setReveal({ line, n: Date.now() });

  if (error) return <div className="p-8"><ErrorBox error={error} /></div>;
  if (!problem) return <div className="p-8"><Loading /></div>;

  const brokenCount = redteam?.tests.filter((t) => t.broke).length ?? 0;

  return (
    <div className="flex flex-col h-screen">
      {/* top strip */}
      <div className="flex items-center gap-4 px-6 py-3 border-b-[1.5px] border-ink">
        <Link href="/arena" className="label hover:text-red">&larr; arena</Link>
        <div className="font-semibold text-[16px]">{problem.title}</div>
        <span className="tag num">{problem.rating ?? "?"}</span>
        <div className="flex gap-1">
          {problem.micro_skills.map((s) => (
            <span key={s} className="tag">{name(s)}</span>
          ))}
        </div>
        {odds !== null && (
          <div className="ml-auto text-[13px]">
            <span className="text-ink-2">your twin says </span>
            <span className={`num font-medium ${odds < 0.5 ? "text-red" : "text-green"}`}>{pct(odds)}</span>
          </div>
        )}
      </div>

      <div className="flex-1 grid grid-cols-[minmax(320px,0.85fr)_minmax(0,1.15fr)] min-h-0">
        {/* statement */}
        <section className="border-r-[1.5px] border-ink overflow-y-auto scroll-thin px-6 py-5">
          <Markdown>{problem.statement}</Markdown>
        </section>

        {/* editor + results */}
        <section className="flex flex-col min-h-0">
          <div className="flex items-center gap-2 px-4 py-2 border-b border-paper-3 bg-paper-2">
            <select
              className="input py-[5px] text-[12px]"
              value=""
              onChange={(e) => e.target.value && loadAttempt(e.target.value)}
            >
              <option value="">load code...</option>
              <option value="__starter">empty template</option>
              {attempts.map((a) => (
                <option key={a.name} value={a.name}>{a.name}.cpp</option>
              ))}
            </select>
            <div className="flex-1" />
            <button className="btn btn-ghost" disabled={!!busy} onClick={() => go("lint")}>Check</button>
            <button className="btn btn-ghost" disabled={!!busy} onClick={() => go("run")}>Run</button>
            <button className="btn btn-ghost" disabled={!!busy || !redteam || brokenCount === 0} onClick={() => go("coach")}
              title={!redteam ? "Run the Red Team first" : brokenCount === 0 ? "Nothing broke, nothing to coach" : ""}>
              Ask coach
            </button>
            <button className="btn btn-red" disabled={!!busy} onClick={() => go("redteam")}>
              {busy === "redteam" ? "attacking..." : "Red team it"}
            </button>
          </div>

          <div className="h-[46%] min-h-[220px] border-b-[1.5px] border-ink">
            <CodeEditor value={code} onChange={edit} marks={marks} revealLine={reveal} />
          </div>

          <div className="flex border-b border-paper-3">
            {(
              [
                ["redteam", `Red team${redteam ? ` · ${brokenCount}/${redteam.tests.length}` : ""}`],
                ["coach", "Coach"],
                ["run", "Run"],
                ["lint", `Check${lint ? ` · ${lint.length}` : ""}`],
                ["setter", `Setter mode${setter && setter.kill_rate !== null ? ` · ${Math.round(setter.kill_rate * 100)}%` : ""}`],
              ] as [Tab, string][]
            ).map(([t, label]) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`px-4 py-2 font-mono text-[12px] uppercase tracking-wide border-r border-paper-3 ${
                  tab === t ? "bg-ink text-paper" : "hover:bg-paper-2"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="flex-1 overflow-y-auto scroll-thin px-5 py-4">
            <ErrorBox error={panelError} />
            {survived && brokenCode && (
              <div className="border-[1.5px] border-green bg-green-soft px-4 py-3 mb-4 flex items-center gap-4">
                <div className="flex-1">
                  <div className="font-medium">It survives now.</div>
                  <div className="text-[12px] text-ink-2">
                    {logged ? <>Logged to your genome: {logged}</> : "You fixed it yourself. Want SPAR to remember what the bug was?"}
                  </div>
                </div>
                {!logged && <button className="btn" onClick={logFix}>Log the fix</button>}
                <Link className="btn btn-ghost" href={`/notes?draft=${id}`}>Write a note</Link>
              </div>
            )}

            {tab === "redteam" && (
              <RedTeamPanel result={redteam} busy={busy === "redteam"} onJump={jump} />
            )}
            {tab === "coach" && <CoachPanel result={coach} busy={busy === "coach"} onJump={jump} />}
            {tab === "run" && (
              <RunPanel stdin={stdin} setStdin={setStdin} result={run} busy={busy === "run"} onRun={() => go("run")} />
            )}
            {tab === "lint" && <LintPanel warnings={lint} busy={busy === "lint"} onJump={jump} />}
            {tab === "setter" && <SetterPanel result={setter} busy={busy === "setter"} onRun={runSetter} />}
          </div>
        </section>
      </div>
    </div>
  );
}
