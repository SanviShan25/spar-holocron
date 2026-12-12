"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { AnimatedGridPattern } from "@/components/magicui/animated-grid-pattern";
import { BlurFade } from "@/components/magicui/blur-fade";
import { BorderBeam } from "@/components/magicui/border-beam";
import { ShimmerButton } from "@/components/magicui/shimmer-button";
import { ErrorBox } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/utils";

// public on purpose: the hosted demo is judged by evaluators who need a working login
const DEMO_LOGIN = { username: "demo", password: "spar-demo-2026" };

const LINES = [
  "finds the input that breaks your code",
  "never hands you the fix",
  "turns every bug into your next problem",
];

export default function LoginPage() {
  return (
    <Suspense>
      <Login />
    </Suspense>
  );
}

function Login() {
  const router = useRouter();
  const next = useSearchParams().get("next") || "/dashboard";
  const { user, ready, login, signup, demo } = useAuth();

  const [mode, setMode] = useState<"login" | "signup">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [handle, setHandle] = useState("");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [line, setLine] = useState(0);

  // only follow same-site paths after login
  const target = next.startsWith("/") && !next.startsWith("//") ? next : "/dashboard";

  useEffect(() => {
    if (ready && user) router.replace(target);
  }, [ready, user, router, target]);

  useEffect(() => {
    const t = setInterval(() => setLine((l) => (l + 1) % LINES.length), 2600);
    return () => clearInterval(t);
  }, []);

  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await fn();
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  };

  const useDemo = () => {
    setMode("login");
    setUsername(DEMO_LOGIN.username);
    setPassword(DEMO_LOGIN.password);
    run(() => login(DEMO_LOGIN.username, DEMO_LOGIN.password));
  };

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    run(() => (mode === "login" ? login(username, password) : signup(username, password, handle, name)));
  };

  return (
    <div className="relative min-h-screen grid lg:grid-cols-[1.1fr_1fr] overflow-hidden">
      {/* left: brand, on a slowly shifting grid */}
      <section className="relative hidden lg:flex flex-col justify-between bg-ink text-paper p-12 overflow-hidden">
        <AnimatedGridPattern
          numSquares={36}
          maxOpacity={0.18}
          duration={3}
          repeatDelay={1}
          className="text-paper/40 fill-red/40 stroke-paper/10 [mask-image:radial-gradient(520px_circle_at_30%_40%,white,transparent)] inset-x-0 inset-y-[-20%] h-[140%] skew-y-6"
        />
        <BlurFade delay={0.05} className="relative">
          <div className="font-mono text-[44px] font-medium tracking-tight leading-none">
            SPAR<span className="text-red">.</span>
          </div>
          <div className="text-paper/60 mt-3 text-[15px]">AI that fights you, so you get better.</div>
        </BlurFade>

        <div className="relative">
          <div className="label !text-paper/50 mb-3">the sparring partner that</div>
          <div className="h-[84px] text-[32px] leading-[1.15] font-semibold tracking-[-0.02em] max-w-[460px]">
            <BlurFade key={line} duration={0.45} offset={14} direction="up">
              {LINES[line]}<span className="text-red">.</span>
            </BlurFade>
          </div>
          <div className="mt-8 grid grid-cols-3 gap-6 max-w-[460px]">
            {[
              ["Red Team", "breaks your code"],
              ["Mutator", "verified variants"],
              ["Twin", "predicts your solve odds"],
            ].map(([t, d], i) => (
              <BlurFade key={t} delay={0.25 + i * 0.12}>
                <div className="border-t border-paper/25 pt-2">
                  <div className="font-mono text-[12px] uppercase tracking-wide">{t}</div>
                  <div className="text-[12px] text-paper/55">{d}</div>
                </div>
              </BlurFade>
            ))}
          </div>
        </div>
        <div className="relative label !text-paper/40">HOL0CRON 2026 · KIIT</div>
      </section>

      {/* right: the form */}
      <section className="relative flex items-center justify-center p-8">
        <BlurFade delay={0.1} className="w-full max-w-[380px]">
          <div className="relative box p-7 overflow-hidden">
            <BorderBeam size={120} duration={7} colorFrom="#c4351f" colorTo="#a86b12" borderWidth={2} />
            <div className="lg:hidden font-mono text-[28px] font-medium mb-4">
              SPAR<span className="text-red">.</span>
            </div>

            <div className="mb-5 border-l-4 border-red bg-red-soft px-4 py-3">
              <div className="text-[13px]">
                <span className="font-semibold">Evaluator?</span> Log in with{" "}
                <span className="font-mono">demo</span> / <span className="font-mono">spar-demo-2026</span>
              </div>
              <button type="button" className="btn btn-red w-full mt-2" disabled={busy} onClick={useDemo}>
                Use demo account
              </button>
            </div>

            <div className="flex mb-6 border-b-[1.5px] border-ink">
              {(["login", "signup"] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => { setMode(m); setError(null); }}
                  className={cn(
                    "flex-1 py-2 font-mono text-[12px] uppercase tracking-wide transition-colors",
                    mode === m ? "bg-ink text-paper" : "hover:bg-paper-2",
                  )}
                >
                  {m === "login" ? "Log in" : "Sign up"}
                </button>
              ))}
            </div>

            <form onSubmit={submit} className="flex flex-col gap-3">
              {mode === "signup" && (
                <Field label="Your name">
                  <input className="input w-full" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />
                </Field>
              )}
              <Field label="Username">
                <input className="input w-full" value={username} onChange={(e) => setUsername(e.target.value)}
                  autoComplete="username" required minLength={3} spellCheck={false} />
              </Field>
              <Field label="Password">
                <input className="input w-full" type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                  autoComplete={mode === "login" ? "current-password" : "new-password"} required minLength={mode === "signup" ? 6 : 1} />
              </Field>
              {mode === "signup" && (
                <Field label="Codeforces handle (optional)">
                  <input className="input w-full" value={handle} onChange={(e) => setHandle(e.target.value)}
                    placeholder="spar_demo" spellCheck={false} />
                </Field>
              )}

              <ErrorBox error={error} />

              <ShimmerButton
                type="submit"
                disabled={busy}
                background="#17140f"
                shimmerColor="#f2d9d2"
                borderRadius="0px"
                className="mt-2 w-full py-3 font-mono text-[12px] uppercase tracking-wide disabled:opacity-50"
              >
                {busy ? "one moment..." : mode === "login" ? "Log in" : "Create account"}
              </ShimmerButton>
            </form>

            <div className="flex items-center gap-3 my-5">
              <div className="flex-1 rule-thin" />
              <span className="label">or</span>
              <div className="flex-1 rule-thin" />
            </div>
            <button className="btn btn-ghost w-full" disabled={busy} onClick={() => run(demo)}>
              Continue with the demo account
            </button>
            <p className="text-[11px] text-ink-3 mt-3 text-center">
              The demo account uses the seeded <span className="font-mono">spar_demo</span> history.
            </p>
          </div>
        </BlurFade>
      </section>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="label block mb-1">{label}</span>
      {children}
    </label>
  );
}
