"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { USE_MOCKS } from "@/lib/api";
import { DEMO_REDTEAM_PROBLEM, lastHandle } from "@/lib/demo";

export default function NavBar() {
  const pathname = usePathname();
  const [handle, setHandle] = useState<string | null>(null);
  useEffect(() => setHandle(lastHandle()), [pathname]);

  const links = [
    { href: handle ? `/twin/${encodeURIComponent(handle)}` : "/", label: "Solver Twin", match: "/twin" },
    { href: handle ? `/forensics/${encodeURIComponent(handle)}` : "/", label: "Forensics", match: "/forensics" },
    { href: `/problem/${DEMO_REDTEAM_PROBLEM}`, label: "Workspace", match: "/problem" },
    { href: "/mutate", label: "Mutator", match: "/mutate" },
    { href: "/company", label: "Company", match: "/company" },
    { href: "/why", label: "Why SPAR", match: "/why" },
  ];

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-bg/85 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-7xl items-center gap-6 px-5">
        <Link href="/" className="flex items-center gap-2 font-bold tracking-tight">
          <span className="grid h-7 w-7 place-items-center rounded-md bg-accent text-sm text-accent-ink">⚔</span>
          SPAR
        </Link>
        <nav className="flex items-center gap-1 overflow-x-auto text-sm">
          {links.map((l) => {
            const active = pathname?.startsWith(l.match);
            return (
              <Link
                key={l.label}
                href={l.href}
                className={`whitespace-nowrap rounded-md px-3 py-1.5 transition ${
                  active ? "bg-panel-2 text-ink" : "text-muted hover:text-ink"
                }`}
              >
                {l.label}
              </Link>
            );
          })}
        </nav>
        {USE_MOCKS && (
          <span className="ml-auto rounded-md border border-warn/40 px-2 py-0.5 text-xs text-warn" title="NEXT_PUBLIC_USE_MOCKS=1">
            mock data
          </span>
        )}
      </div>
    </header>
  );
}
