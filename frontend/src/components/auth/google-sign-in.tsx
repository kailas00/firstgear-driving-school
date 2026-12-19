"use client";

import { useEffect, useRef, useState } from "react";
import { ApiError, apiFetch } from "@/lib/api";
import type { Me } from "@/lib/types";

interface GoogleIdApi {
  initialize: (opts: {
    client_id: string;
    callback: (res: { credential: string }) => void;
    ux_mode?: "popup" | "redirect";
  }) => void;
  renderButton: (el: HTMLElement, opts: Record<string, unknown>) => void;
}

declare global {
  interface Window {
    google?: { accounts: { id: GoogleIdApi } };
  }
}

const SCRIPT_SRC = "https://accounts.google.com/gsi/client";

function loadScript(): Promise<void> {
  return new Promise((resolve, reject) => {
    if (window.google?.accounts?.id) return resolve();
    const existing = document.querySelector<HTMLScriptElement>(`script[src="${SCRIPT_SRC}"]`);
    const script = existing ?? document.createElement("script");
    script.addEventListener("load", () => resolve());
    script.addEventListener("error", () => reject(new Error("load failed")));
    if (!existing) {
      script.src = SCRIPT_SRC;
      script.async = true;
      document.head.appendChild(script);
    }
  });
}

/**
 * Google's own "Sign in with Google" button. Google gives us a signed ID
 * token; the server checks it with Google before logging the person in.
 */
export function GoogleSignIn({
  clientId,
  onSignedIn,
  onError,
}: {
  clientId: string;
  onSignedIn: (me: Me) => void;
  onError: (message: string) => void;
}) {
  const holder = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    loadScript()
      .then(() => {
        if (cancelled || !holder.current || !window.google) return;
        window.google.accounts.id.initialize({
          client_id: clientId,
          ux_mode: "popup",
          callback: async ({ credential }) => {
            try {
              await apiFetch("/api/auth/csrf");
              const me = await apiFetch<Me>("/api/auth/google/login", {
                method: "POST",
                body: JSON.stringify({ credential }),
              });
              onSignedIn(me);
            } catch (err) {
              onError(err instanceof ApiError ? err.message : "Google sign-in did not work. Please try again.");
            }
          },
        });
        window.google.accounts.id.renderButton(holder.current, {
          theme: "outline",
          size: "large",
          shape: "pill",
          text: "continue_with",
          width: holder.current.offsetWidth || 320,
        });
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [clientId, onSignedIn, onError]);

  if (failed) {
    return (
      <p className="rounded-xl bg-muted px-3 py-2 text-center text-xs text-muted-foreground">
        Could not reach Google. Check the internet, or log in with your username and password.
      </p>
    );
  }
  return <div ref={holder} className="flex min-h-11 w-full justify-center" />;
}
