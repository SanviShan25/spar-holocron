"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { auth } from "./api";
import { useHandle } from "./handle";
import type { Session, User } from "./types";

const KEY = "spar.token";

type AuthState = {
  user: User | null;
  ready: boolean; // false until we've checked the saved token
  login: (username: string, password: string) => Promise<void>;
  signup: (username: string, password: string, handle: string, name: string) => Promise<void>;
  demo: () => Promise<void>;
  logout: () => void;
};

const Ctx = createContext<AuthState>({
  user: null, ready: false,
  login: async () => {}, signup: async () => {}, demo: async () => {}, logout: () => {},
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const { setHandle } = useHandle();
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const token = window.localStorage.getItem(KEY);
    if (!token) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- localStorage is only readable after mount
      setReady(true);
      return;
    }
    auth.me(token)
      .then((u) => setUser(u))
      .catch(() => window.localStorage.removeItem(KEY))
      .finally(() => setReady(true));
  }, []);

  const start = useCallback(
    (s: Session) => {
      window.localStorage.setItem(KEY, s.token);
      setUser(s.user);
      // the rest of the app keys everything off the Codeforces handle, so logging in sets it
      setHandle(s.user.handle);
    },
    [setHandle],
  );

  const value: AuthState = {
    user,
    ready,
    login: async (u, p) => start(await auth.login(u, p)),
    signup: async (u, p, h, n) => start(await auth.signup(u, p, h, n)),
    demo: async () => start(await auth.demo()),
    logout: () => {
      window.localStorage.removeItem(KEY);
      setUser(null);
    },
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const useAuth = () => useContext(Ctx);
