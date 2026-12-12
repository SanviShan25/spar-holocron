"use client";

import { useEffect, useState } from "react";
import { api } from "./api";
import type { Skill } from "./types";

let cache: Skill[] | null = null;

/** Skill id -> human name. Falls back to prettifying the id while the list loads. */
export function useSkillNames() {
  const [skills, setSkills] = useState<Skill[]>(cache ?? []);
  useEffect(() => {
    if (cache) return;
    api.skills().then((s) => {
      cache = s;
      setSkills(s);
    }).catch(() => {});
  }, []);
  const name = (id: string) => skills.find((s) => s.id === id)?.name ?? prettySkill(id);
  return { skills, name };
}

export function prettySkill(id: string) {
  const s = id.replace(/^sk_/, "").replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function timeAgo(ts?: number) {
  if (!ts) return "";
  const s = Date.now() / 1000 - ts;
  if (s < 3600) return `${Math.max(1, Math.round(s / 60))} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  const days = Math.round(s / 86400);
  return days === 1 ? "yesterday" : `${days} days ago`;
}
