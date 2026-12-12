"use client";

import type { ReactNode } from "react";

export function PageHead({ kicker, title, children }: { kicker: string; title: ReactNode; children?: ReactNode }) {
  return (
    <header className="px-8 pt-7 pb-5 border-b-[1.5px] border-ink">
      <div className="label">{kicker}</div>
      <h1 className="text-[30px] font-semibold tracking-[-0.02em] leading-tight mt-1">{title}</h1>
      {children && <div className="mt-2 text-ink-2 max-w-[720px]">{children}</div>}
    </header>
  );
}

export function ErrorBox({ error, onRetry }: { error: string | null; onRetry?: () => void }) {
  if (!error) return null;
  return (
    <div className="border-l-4 border-red bg-red-soft px-4 py-3 my-3 flex items-start justify-between gap-4">
      <div className="whitespace-pre-wrap text-[13px]">{error}</div>
      {onRetry && (
        <button className="btn btn-ghost" onClick={onRetry}>
          retry
        </button>
      )}
    </div>
  );
}

export function Loading({ text = "loading" }: { text?: string }) {
  return <div className="label blink py-6">{text}...</div>;
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="text-ink-3 py-6">{children}</div>;
}

/** Horizontal meter, used for skill ratings and p_solve. No rounded pills. */
export function Meter({ value, max = 1, tone = "ink" }: { value: number; max?: number; tone?: "ink" | "red" | "green" | "amber" }) {
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  const color = { ink: "bg-ink", red: "bg-red", green: "bg-green", amber: "bg-amber" }[tone];
  return (
    <div className="h-[8px] bg-paper-3 w-full">
      <div className={`h-full ${color}`} style={{ width: `${pct}%` }} />
    </div>
  );
}

export function Verdict({ v }: { v: string }) {
  const cls = v === "OK" ? "tag-green" : v === "CE" ? "" : "tag-red";
  return <span className={`tag ${cls}`}>{v}</span>;
}

export function pct(p: number) {
  return `${Math.round(p * 100)}%`;
}
