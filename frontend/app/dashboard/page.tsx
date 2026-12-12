"use client";

import Link from "next/link";
import { motion } from "motion/react";
import { useEffect, useMemo, useState } from "react";
import { AnimatedGridPattern } from "@/components/magicui/animated-grid-pattern";
import { AnimatedList } from "@/components/magicui/animated-list";
import { BlurFade } from "@/components/magicui/blur-fade";
import { BorderBeam } from "@/components/magicui/border-beam";
import { Marquee } from "@/components/magicui/marquee";
import { NumberTicker } from "@/components/magicui/number-ticker";
import { ShimmerButton } from "@/components/magicui/shimmer-button";
import { pct } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useHandle } from "@/lib/handle";
import { useSkillNames } from "@/lib/skills";
import type { Genome, Note, ProblemSummary, Today, Twin } from "@/lib/types";

type Data = { twin?: Twin; problems?: ProblemSummary[]; genome?: Genome; notes?: Note[]; today?: Today };


const FEATURES = [
  { href: "/arena", title: "Arena", kicker: "Red Team", text: "Paste your code. It hunts for the input that breaks it and never shows the fix." },
  { href: "/arena", title: "Setter mode", kicker: "Test effectiveness", text: "Every test against every wrong solution: kill matrix, coverage gaps, smallest counterexamples." },
  { href: "/mutate", title: "Mutator", kicker: "Verified variants", text: "A new problem aimed at your weakest skill, accepted only if ref == brute on 1000 tests." },
  { href: "/forensics", title: "Forensics", kicker: "Contest replay", text: "How you actually play: time pressure, abandoned problems, wrong-answer rate by rating." },
  { href: "/", title: "Solver Twin", kicker: "Skill model", text: "One Elo rating per micro-skill. Predicts your solve odds before you open a problem." },
  { href: "/genome", title: "Bug genome", kicker: "Your mistakes", text: "The bugs you keep making, counted and turned into a personal lint." },
];

export default function DashboardPage() {
  const { user } = useAuth();
  const { handle } = useHandle();
  const { name } = useSkillNames();
  const [d, setD] = useState<Data>({});

  useEffect(() => {
    let live = true;
    // each source loads on its own; one slow or failing endpoint doesn't blank the dashboard
    const put = <K extends keyof Data>(k: K) => (v: Data[K]) => live && setD((s) => ({ ...s, [k]: v }));
    api.twin(handle).then(put("twin")).catch(() => {});
    api.problems().then(put("problems")).catch(() => {});
    api.genome(handle).then(put("genome")).catch(() => {});
    api.notes(handle).then(put("notes")).catch(() => {});
    api.today(handle).then(put("today")).catch(() => {});
    return () => { live = false; };
  }, [handle]);

  const skills = useMemo(
    () => (d.twin ? Object.entries(d.twin.skills).sort((a, b) => a[1] - b[1]).slice(0, 8) : []),
    [d.twin],
  );
  // scale bars to the spread of this user's ratings, so 1150 vs 1250 is visible at a glance
  const lo = skills.length ? Math.floor((Math.min(...skills.map((x) => x[1])) - 80) / 50) * 50 : 1000;
  const hi = skills.length ? Math.ceil((Math.max(...skills.map((x) => x[1])) + 40) / 50) * 50 : 1600;
  const bugs = d.genome ? Object.values(d.genome.categories).reduce((a, b) => a + b, 0) : 0;
  const weakest = d.twin?.weakest?.[0];

  const stats: [string, number | undefined, string?][] = [
    ["Problems attempted", d.twin?.attempted],
    ["Solved", d.twin?.solved],
    ["Skills tracked", d.twin ? Object.keys(d.twin.skills).length : undefined],
    ["Bugs logged", d.genome ? bugs : undefined, "text-red"],
    ["Notes written", d.notes?.length],
    ["Due for revision", d.today ? (d.today.due_count ?? d.today.items.length) : undefined],
  ];

  return (
    <div className="pb-12">
      {/* hero */}
      <section className="relative overflow-hidden bg-ink text-paper px-8 pt-9 pb-8">
        <AnimatedGridPattern
          numSquares={40}
          maxOpacity={0.16}
          duration={3}
          repeatDelay={0.8}
          className="text-paper/30 fill-red/50 stroke-paper/10 [mask-image:radial-gradient(700px_circle_at_75%_30%,white,transparent)] inset-x-0 inset-y-[-30%] h-[160%] skew-y-6"
        />
        <div className="relative flex flex-wrap items-end gap-8 justify-between">
          <div>
            <BlurFade delay={0.05}>
              <div className="label !text-paper/50">dashboard · {handle}</div>
            </BlurFade>
            <BlurFade delay={0.12}>
              <h1 className="text-[34px] font-semibold tracking-[-0.02em] leading-tight mt-1">
                Welcome back, {user?.name ?? "fighter"}<span className="text-red">.</span>
              </h1>
            </BlurFade>
            <BlurFade delay={0.2}>
              <p className="text-paper/65 mt-2 max-w-[560px]">
                {weakest ? (
                  <>Your twin says your weakest skill right now is <b className="text-paper">{name(weakest)}</b>. Go get it broken.</>
                ) : (
                  <>Loading your twin...</>
                )}
              </p>
            </BlurFade>
          </div>
          <BlurFade delay={0.3} className="flex gap-3">
            <Link href="/arena">
              <ShimmerButton background="#c4351f" shimmerColor="#ffffff" borderRadius="0px"
                className="px-5 py-3 font-mono text-[12px] uppercase tracking-wide">
                Enter the Arena &rarr;
              </ShimmerButton>
            </Link>
            {weakest && (
              <Link href={`/mutate?skill=${weakest}`} className="btn btn-ghost !text-paper !border-paper/40 hover:!bg-paper hover:!text-ink self-center">
                Train weakest
              </Link>
            )}
          </BlurFade>
        </div>

        <div className="relative grid grid-cols-3 md:grid-cols-6 gap-6 mt-8 pt-6 border-t border-paper/15">
          {stats.map(([label, v, cls], i) => (
            <BlurFade key={label} delay={0.35 + i * 0.06}>
              <div className="label !text-paper/45">{label}</div>
              <div className={`num text-[30px] leading-tight ${cls ?? ""}`}>
                {v === undefined ? <span className="text-paper/30">–</span> : v === 0 ? "0" : <NumberTicker value={v} className="text-inherit" />}
              </div>
            </BlurFade>
          ))}
        </div>
      </section>

      {/* problem marquee */}
      {d.problems && d.problems.length > 0 && (
        <section className="border-b-[1.5px] border-ink py-3 bg-paper-2">
          <Marquee pauseOnHover className="[--duration:38s] [--gap:0.75rem]">
            {d.problems.map((p) => (
              <Link key={p.id} href={`/arena/${p.id}`}
                className="flex items-center gap-3 border-[1.5px] border-ink bg-paper px-4 py-2 hover:bg-ink hover:text-paper transition-colors">
                <span className="font-medium">{p.title}</span>
                <span className="tag num">{p.rating ?? "?"}</span>
                <span className="text-[11px] opacity-60">{p.micro_skills.map(name).join(" · ")}</span>
              </Link>
            ))}
          </Marquee>
        </section>
      )}

      <div className="px-8 pt-7 grid lg:grid-cols-[1.15fr_1fr] gap-8">
        {/* skill pulse */}
        <section>
          <div className="flex items-baseline justify-between mb-3">
            <h2 className="text-[17px] font-semibold">Skill pulse</h2>
            <Link href="/" className="label link">full twin &rarr;</Link>
          </div>
          <div className="box p-5 relative overflow-hidden">
            {skills.length === 0 && <div className="label blink py-4">reading your submissions...</div>}
            {skills.map(([id, r], i) => {
              const weak = d.twin?.weakest.includes(id);
              const w = Math.max(3, Math.min(100, ((r - lo) / (hi - lo)) * 100));
              return (
                <div key={id} className="grid grid-cols-[150px_1fr_44px] items-center gap-3 py-[7px]">
                  <div className="text-[13px] truncate">{name(id)}</div>
                  <div className="h-[10px] bg-paper-3 relative overflow-hidden">
                    <motion.div
                      className={`h-full ${weak ? "bg-red" : "bg-ink"}`}
                      initial={{ width: 0 }}
                      animate={{ width: `${w}%` }}
                      transition={{ duration: 1.1, delay: 0.15 + i * 0.08, ease: [0.22, 1, 0.36, 1] }}
                    />
                    {/* a slow sheen so the bars never look frozen */}
                    <motion.div
                      className="absolute inset-y-0 w-16 bg-gradient-to-r from-transparent via-paper/40 to-transparent"
                      initial={{ left: "-20%" }}
                      animate={{ left: "120%" }}
                      transition={{ duration: 2.4, delay: 1.4 + i * 0.25, repeat: Infinity, repeatDelay: 4 }}
                    />
                  </div>
                  <div className="num text-right text-[13px]">
                    <NumberTicker value={Math.round(r)} startValue={lo} delay={0.15 + i * 0.08} />
                  </div>
                </div>
              );
            })}
          </div>

          {d.twin && d.twin.recommended.length > 0 && (
            <div className="mt-6">
              <h2 className="text-[17px] font-semibold mb-3">Next up, in your 55–70% zone</h2>
              <div className="grid sm:grid-cols-3 gap-3">
                {d.twin.recommended.slice(0, 3).map((r, i) => (
                  <BlurFade key={r.problem_id} delay={0.2 + i * 0.1} inView>
                    <div className="box p-3 h-full hover:-translate-y-[2px] transition-transform">
                      <div className="font-medium text-[13px] leading-snug">{r.name}</div>
                      <div className="text-[11px] text-ink-3">{r.problem_id} · {r.rating}</div>
                      <div className="num text-[22px] text-green mt-1">{pct(r.p_solve)}</div>
                      <div className="label">p(solve)</div>
                    </div>
                  </BlurFade>
                ))}
              </div>
            </div>
          )}
        </section>

        {/* live feed */}
        <section>
          <div className="flex items-baseline justify-between mb-3">
            <h2 className="text-[17px] font-semibold">Live from your training log</h2>
            <span className="flex items-center gap-2 label">
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping bg-red opacity-60" />
                <span className="relative inline-flex h-2 w-2 bg-red" />
              </span>
              live
            </span>
          </div>
          <Feed genome={d.genome} notes={d.notes} />
        </section>
      </div>

      {/* features */}
      <section className="px-8 pt-9">
        <h2 className="text-[17px] font-semibold mb-3">Your sparring tools</h2>
        <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {FEATURES.map((f, i) => (
            <BlurFade key={f.title} delay={0.1 + i * 0.07} inView>
              <Link
                href={f.href === "/forensics" ? `/forensics/${encodeURIComponent(handle)}` : f.href}
                className="group relative block box p-5 h-full overflow-hidden hover:bg-paper-2 transition-colors"
              >
                <BorderBeam size={90} duration={8} delay={i * 1.3} colorFrom="#c4351f" colorTo="#a86b12" borderWidth={1.5} />
                <div className="label">{f.kicker}</div>
                <div className="text-[19px] font-semibold tracking-[-0.01em] mt-1 group-hover:text-red transition-colors">
                  {f.title} <span className="inline-block transition-transform group-hover:translate-x-1">&rarr;</span>
                </div>
                <p className="text-[13px] text-ink-2 mt-2">{f.text}</p>
              </Link>
            </BlurFade>
          ))}
        </div>
      </section>
    </div>
  );
}

type FeedItem = { key: string; tag: string; tone: "red" | "green" | "ink"; title: string; sub: string };

/** Real entries from the genome and notes, replayed in a loop so the panel keeps moving. */
function Feed({ genome, notes }: { genome?: Genome; notes?: Note[] }) {
  const items = useMemo<FeedItem[]>(() => {
    const bugs: FeedItem[] = (genome?.recent ?? []).slice(0, 6).map((g, i) => ({
      key: `g${i}`, tag: genome?.labels?.[g.category] ?? g.category.replace(/_/g, " "), tone: "red",
      title: g.description, sub: g.problem_id ? `bug genome · ${g.problem_id}` : "bug genome",
    }));
    const written: FeedItem[] = (notes ?? []).slice(0, 4).map((n, i) => ({
      key: `n${i}`, tag: "note", tone: "green", title: n.title,
      sub: n.key_observation ? n.key_observation.slice(0, 90) : "note",
    }));
    // alternate bugs and notes so the feed doesn't read as one long list of mistakes
    const out: FeedItem[] = [];
    for (let i = 0; i < Math.max(bugs.length, written.length); i++) {
      if (bugs[i]) out.push(bugs[i]);
      if (written[i]) out.push(written[i]);
    }
    if (genome?.top_warning) out.push({ key: "w", tag: "watch out", tone: "ink", title: genome.top_warning, sub: "from your genome" });
    return out;
  }, [genome, notes]);

  const [round, setRound] = useState(0);
  useEffect(() => {
    if (!items.length) return;
    const t = setInterval(() => setRound((r) => r + 1), items.length * 1400 + 4000);
    return () => clearInterval(t);
  }, [items.length]);

  if (!genome && !notes) return <div className="box p-5 label blink">loading your log...</div>;
  if (!items.length) return <div className="box p-5 text-ink-3">Nothing logged yet. Break something in the Arena.</div>;

  return (
    <div className="box p-4 h-[430px] overflow-hidden relative">
      <AnimatedList key={round} delay={1400} className="items-stretch gap-3">
        {items.map((it) => (
          <div key={it.key} className="border-[1.5px] border-ink bg-paper px-3 py-2 flex gap-3 items-start">
            <span className={`tag shrink-0 ${it.tone === "red" ? "tag-red" : it.tone === "green" ? "tag-green" : "tag-ink"}`}>{it.tag}</span>
            <div className="min-w-0">
              <div className="text-[13px] leading-snug">{it.title}</div>
              <div className="text-[11px] text-ink-3 truncate">{it.sub}</div>
            </div>
          </div>
        ))}
      </AnimatedList>
      <div className="pointer-events-none absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-paper to-transparent" />
    </div>
  );
}
