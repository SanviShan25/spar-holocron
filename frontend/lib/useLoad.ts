"use client";

import { useEffect, useState } from "react";

/**
 * Fetch something whenever `key` changes. Data from an older key is never shown, so there is no
 * "reset to null" step inside the effect (React's lint rules don't like those, and rightly so).
 */
export function useLoad<T>(fn: () => Promise<T>, key: string) {
  const [nonce, setNonce] = useState(0);
  const [st, setSt] = useState<{ k: string; data?: T; error?: string }>({ k: "" });
  const k = `${key}#${nonce}`;

  useEffect(() => {
    let live = true;
    fn().then(
      (data) => live && setSt({ k, data }),
      (e: Error) => live && setSt({ k, error: e.message }),
    );
    return () => {
      live = false;
    };
    // fn is recreated every render; the key says when it actually needs to run again
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [k]);

  const fresh = st.k === k;
  return {
    data: fresh ? (st.data ?? null) : null,
    error: fresh ? (st.error ?? null) : null,
    reload: () => setNonce((n) => n + 1),
  };
}
