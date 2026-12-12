"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BlurFade } from "@/components/magicui/blur-fade";
import { Loading } from "@/components/ui";
import { USE_MOCKS, onWaking, wake } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useHandle } from "@/lib/handle";

// pages that work without logging in (the login page itself)
const PUBLIC = ["/login"];

const NAV = [
  { href: "/dashboard", label: "Dashboard", hint: "everything at a glance" },
  { href: "/", label: "Twin", hint: "your skill model" },
  { href: "/forensics", label: "Forensics", hint: "how you play contests" },
  { href: "/arena", label: "Arena", hint: "get your code broken" },
  { href: "/mutate", label: "Mutator", hint: "a problem for your weak spot" },
  { href: "/genome", label: "Bug genome", hint: "what you keep getting wrong" },
  { href: "/notes", label: "Notes", hint: "" },
  { href: "/quiz", label: "Quiz", hint: "" },
  { href: "/revise", label: "Revise", hint: "" },
  { href: "/company", label: "Club view", hint: "" },
];

export default function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const { user, ready, logout } = useAuth();
  const isPublic = PUBLIC.includes(path);

  useEffect(() => {
    if (ready && !user && !isPublic) router.replace(`/login?next=${encodeURIComponent(path)}`);
  }, [ready, user, isPublic, path, router]);

  if (isPublic) return <>{children}</>;
  if (!ready || !user) return <div className="p-8"><Loading text="checking your session" /></div>;
  return <SignedIn path={path} user={user} logout={logout}>{children}</SignedIn>;
}

function SignedIn({
  children, path, user, logout,
}: { children: React.ReactNode; path: string; user: { name: string; username: string }; logout: () => void }) {
  const { handle, setHandle } = useHandle();
  const [draft, setDraft] = useState<string | null>(null);

  const active = (href: string) => (href === "/" ? path === "/" : path.startsWith(href));

  return (
    <div className="min-h-screen flex">
      <aside className="w-[212px] shrink-0 border-r-[1.5px] border-ink flex flex-col sticky top-0 h-screen">
        <Link href="/" className="block px-5 pt-5 pb-4 border-b-[1.5px] border-ink">
          <div className="font-mono text-[26px] font-medium tracking-tight leading-none">
            SPAR<span className="text-red">.</span>
          </div>
          <div className="text-[12px] text-ink-2 mt-2 leading-snug">
            fights you,<br />so you get better
          </div>
        </Link>

        <nav className="flex-1 py-3">
          {NAV.map((n, i) => (
            <Link
              key={n.href}
              href={n.href === "/forensics" ? `/forensics/${encodeURIComponent(handle)}` : n.href}
              className={`group flex items-baseline gap-3 px-5 py-[7px] ${
                active(n.href) ? "bg-ink text-paper" : "hover:bg-paper-2"
              }`}
            >
              <span className={`num text-[11px] ${active(n.href) ? "text-paper/60" : "text-ink-3"}`}>
                {String(i + 1).padStart(2, "0")}
              </span>
              <span>
                <span className="block text-[14px]">{n.label}</span>
                {n.hint && (
                  <span className={`block text-[11px] leading-tight ${active(n.href) ? "text-paper/60" : "text-ink-3"}`}>
                    {n.hint}
                  </span>
                )}
              </span>
            </Link>
          ))}
        </nav>

        <div className="border-t-[1.5px] border-ink px-5 py-4">
          <div className="label mb-1">Codeforces handle</div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (draft !== null) setHandle(draft);
              setDraft(null);
            }}
          >
            <input
              className="input w-full"
              value={draft ?? handle}
              onChange={(e) => setDraft(e.target.value)}
              onBlur={() => {
                if (draft !== null) setHandle(draft);
                setDraft(null);
              }}
              spellCheck={false}
            />
          </form>
          {USE_MOCKS && <div className="mt-2 tag tag-red">mock data</div>}
          <div className="mt-3 pt-3 border-t border-paper-3 flex items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="text-[13px] font-medium truncate">{user.name}</div>
              <div className="text-[11px] text-ink-3 truncate">@{user.username}</div>
            </div>
            <button className="label link" onClick={logout}>log out</button>
          </div>
        </div>
      </aside>

      <main className="flex-1 min-w-0">
        <WakeNotice />
        {/* every page change fades in; keyed by path so it replays on navigation. Not the editor page:
            a transformed parent would misplace Monaco's fixed-position widgets (suggest, hover). */}
        {path.startsWith("/arena/") ? (
          children
        ) : (
          <BlurFade key={path} duration={0.35} blur="4px" offset={8}>
            {children}
          </BlurFade>
        )}
      </main>
    </div>
  );
}

/** Shown while requests are being retried because the free server is asleep or booting. */
function WakeNotice() {
  const [waking, setWaking] = useState(false);
  useEffect(() => {
    const off = onWaking(setWaking);
    wake(); // start the server booting as soon as someone opens the site
    return off;
  }, []);
  if (!waking) return null;
  return (
    <div role="status" className="sticky top-0 z-20 border-b-[1.5px] border-ink bg-amber-soft px-8 py-2 text-[13px]">
      <span className="label blink mr-2">waking</span>
      Waking up the free server, this can take up to a minute&hellip;
    </div>
  );
}
