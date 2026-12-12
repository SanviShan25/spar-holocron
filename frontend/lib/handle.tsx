"use client";

import { createContext, useContext, useEffect, useState } from "react";

export const DEFAULT_HANDLE = "spar_demo";
const KEY = "spar.handle";

const Ctx = createContext<{ handle: string; setHandle: (h: string) => void }>({
  handle: DEFAULT_HANDLE,
  setHandle: () => {},
});

export function HandleProvider({ children }: { children: React.ReactNode }) {
  const [handle, setHandleState] = useState(DEFAULT_HANDLE);

  useEffect(() => {
    const saved = window.localStorage.getItem(KEY);
    // eslint-disable-next-line react-hooks/set-state-in-effect -- localStorage is only readable after mount
    if (saved) setHandleState(saved);
  }, []);

  const setHandle = (h: string) => {
    const clean = h.trim();
    if (!clean) return;
    window.localStorage.setItem(KEY, clean);
    setHandleState(clean);
  };

  return <Ctx.Provider value={{ handle, setHandle }}>{children}</Ctx.Provider>;
}

export const useHandle = () => useContext(Ctx);
