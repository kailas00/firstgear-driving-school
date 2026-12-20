"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, XCircle } from "lucide-react";
import { FirstGearLogo } from "@/components/firstgear-logo";
import { BackHomeLink } from "@/components/back-home-link";
import { apiFetch, ApiError } from "@/lib/api";
import { useT } from "@/lib/i18n";

type State = { kind: "working" } | { kind: "ok" } | { kind: "error"; message: string };

function Verify() {
  const t = useT();
  const token = useSearchParams().get("token");
  const qc = useQueryClient();
  const started = useRef(false);
  const [state, setState] = useState<State>(
    token ? { kind: "working" } : { kind: "error", message: "This link is missing its code. Open the email and tap the link again." },
  );
  const [signedIn, setSignedIn] = useState(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    apiFetch<{ detail: string }>("/api/auth/email/verify", {
      method: "POST",
      body: JSON.stringify({ token }),
    })
      .then(() => {
        setState({ kind: "ok" });
        qc.invalidateQueries({ queryKey: ["me"] });
      })
      .catch((err) =>
        setState({
          kind: "error",
          message: err instanceof ApiError ? err.message : "Could not confirm your email. Please try again.",
        }),
      );
    apiFetch("/api/auth/me")
      .then(() => setSignedIn(true))
      .catch(() => setSignedIn(false));
  }, [token, qc]);

  const pill =
    "inline-flex h-11 w-full items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground hover:opacity-90";

  return (
    <div className="space-y-4 rounded-3xl border bg-card p-6 text-center sm:p-8">
      {state.kind === "working" && <p className="text-sm text-muted-foreground">{t("Confirming your email...")}</p>}
      {state.kind === "ok" && (
        <>
          <CheckCircle2 className="mx-auto size-10 text-green-600" />
          <h1 className="text-2xl font-semibold tracking-tight">{t("Email confirmed. You will now get reminders.")}</h1>
          <Link href={signedIn ? "/dashboard" : "/login"} className={pill}>
            {signedIn ? t("Go to dashboard") : t("Log in")}
          </Link>
        </>
      )}
      {state.kind === "error" && (
        <>
          <XCircle className="mx-auto size-10 text-destructive" />
          <h1 className="text-xl font-semibold tracking-tight">{t(state.message)}</h1>
          <Link href="/account" className={pill}>
            {t("Go to your account")}
          </Link>
        </>
      )}
    </div>
  );
}

export default function VerifyEmailPage() {
  return (
    <div className="min-h-screen bg-background px-4 py-10 text-foreground">
      <div className="mx-auto max-w-md space-y-6">
        <BackHomeLink />
        <Link href="/" className="inline-flex items-center">
          <FirstGearLogo />
        </Link>
        <Suspense fallback={null}>
          <Verify />
        </Suspense>
      </div>
    </div>
  );
}
