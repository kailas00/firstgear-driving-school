"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight, CarFront } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import type { LoginPayload, Me, Role } from "@/lib/types";
import { CodeInput } from "@/components/auth/code-input";
import { WhatsAppLogin } from "@/components/auth/whatsapp-login";
import { GoogleSignIn } from "@/components/auth/google-sign-in";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { LanguageSwitcher, useT } from "@/lib/i18n";

const RATE_LIMIT_COPY = "Too many tries. Wait a few minutes and try again.";

const DEMO_ROLES: { role: Role; label: string; user: string }[] = [
  { role: "OWNER", label: "Owner", user: "owner" },
  { role: "STAFF", label: "Staff", user: "staff1" },
  { role: "INSTRUCTOR", label: "Instructor", user: "instructor1" },
  { role: "LEARNER", label: "Learner", user: "learner1" },
  { role: "PARENT", label: "Parent", user: "parent1" },
  { role: "MECHANIC", label: "Mechanic", user: "mechanic1" },
];

type LoginResponse = Me | { otp_required: true; phone_hint: string };

function GoogleIcon() {
  return (
    <svg viewBox="0 0 24 24" className="size-4 shrink-0" aria-hidden="true">
      <path
        fill="#4285F4"
        d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
      />
      <path
        fill="#34A853"
        d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
      />
      <path
        fill="#FBBC05"
        d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z"
      />
      <path
        fill="#EA4335"
        d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
      />
    </svg>
  );
}

export default function LoginPage() {
  const router = useRouter();
  const t = useT();
  const queryClient = useQueryClient();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [pending2FaHint, setPending2FaHint] = useState<string | null>(null);
  const [twoFaCode, setTwoFaCode] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [googleNotice, setGoogleNotice] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [demoEnabled, setDemoEnabled] = useState(false);
  const [demoBusy, setDemoBusy] = useState<Role | null>(null);
  const [showWhatsApp, setShowWhatsApp] = useState(false);
  const [googleClientId, setGoogleClientId] = useState("");

  useEffect(() => {
    apiFetch<{ enabled: boolean }>("/api/auth/demo")
      .then((d) => setDemoEnabled(d.enabled))
      .catch(() => setDemoEnabled(false));
    apiFetch<{ enabled: boolean; client_id: string }>("/api/auth/google")
      .then((g) => setGoogleClientId(g.enabled ? g.client_id : ""))
      .catch(() => setGoogleClientId(""));
  }, []);

  async function handlePasswordSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setGoogleNotice(null);
    setSubmitting(true);

    try {
      await apiFetch("/api/auth/csrf");
      const payload: LoginPayload = {
        username: username.trim(),
        password,
      };
      const res = await apiFetch<LoginResponse>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      if ("otp_required" in res && res.otp_required) {
        setPending2FaHint(res.phone_hint);
        setTwoFaCode("");
        return;
      }
      queryClient.setQueryData(["me"], res);
      router.replace("/dashboard");
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorMessage(error.status === 429 ? RATE_LIMIT_COPY : error.message);
      } else {
        setErrorMessage("Could not log in. Check your username and password.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handle2FaSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setSubmitting(true);

    try {
      await apiFetch("/api/auth/csrf");
      const me = await apiFetch<Me>("/api/auth/otp/verify-2fa", {
        method: "POST",
        body: JSON.stringify({ code: twoFaCode }),
      });
      queryClient.setQueryData(["me"], me);
      router.replace("/dashboard");
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorMessage(error.status === 429 ? RATE_LIMIT_COPY : error.message);
      } else {
        setErrorMessage("That code did not work. Try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDemoClick(role: Role) {
    setErrorMessage(null);
    setGoogleNotice(null);
    setDemoBusy(role);
    try {
      await apiFetch("/api/auth/csrf");
      const me = await apiFetch<Me>("/api/auth/demo/login", {
        method: "POST",
        body: JSON.stringify({ role }),
      });
      queryClient.setQueryData(["me"], me);
      router.replace("/dashboard");
    } catch (error) {
      setErrorMessage(
        error instanceof ApiError
          ? error.message
          : "One-click login is switched off on this server. Use a username and password."
      );
      setDemoBusy(null);
    }
  }

  function handleGoogleClick() {
    setErrorMessage(null);
    setGoogleNotice(
      "Google sign-in is not set up on this server yet. Please log in with your username and password."
    );
  }

  const handleGoogleSignedIn = useCallback(
    (me: Me) => {
      queryClient.setQueryData(["me"], me);
      router.replace("/dashboard");
    },
    [queryClient, router]
  );
  const handleGoogleError = useCallback((message: string) => setErrorMessage(message), []);

  return (
    <main className="min-h-screen bg-background px-5 py-8 text-foreground">
      <div className="mx-auto flex max-w-md flex-col gap-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link href="/" className="flex items-center gap-2 text-lg font-semibold tracking-tight">
            <CarFront className="size-5 text-brand-olive" />
            <span>FirstGear</span>
          </Link>
          <div className="flex items-center gap-3">
            <LanguageSwitcher />
            <Link href="/enquire" className="text-sm text-muted-foreground hover:text-foreground">
              {t("Book a free trial")}
            </Link>
          </div>
        </div>

        <section className="rounded-3xl border bg-card p-6 sm:p-8">
          <div className="space-y-1.5">
            <h1 className="text-3xl font-semibold tracking-tight">{t("Log in")}</h1>
            <p className="text-sm text-muted-foreground">
              {t("Enter your username and password. No WhatsApp code is needed.")}
            </p>
          </div>

          <div className="mt-6">
            {showWhatsApp ? (
              <div className="space-y-4">
                <p className="rounded-xl bg-muted px-3.5 py-2.5 text-xs text-muted-foreground">
                  WhatsApp codes need an internet connection. If offline, go back and use username and password.
                </p>
                <WhatsAppLogin />
                <button
                  type="button"
                  onClick={() => setShowWhatsApp(false)}
                  className="text-sm font-medium text-foreground underline underline-offset-4"
                >
                  Back to username and password
                </button>
              </div>
            ) : pending2FaHint ? (
              <form onSubmit={handle2FaSubmit} className="space-y-4">
                <p className="rounded-xl bg-accent/45 px-3.5 py-2.5 text-sm">
                  Enter the code sent to <span className="font-semibold">{pending2FaHint}</span>.
                </p>
                <CodeInput
                  id="staff-2fa-code"
                  value={twoFaCode}
                  onChange={setTwoFaCode}
                  disabled={submitting}
                />
                {errorMessage && (
                  <p role="alert" className="rounded-xl bg-destructive/10 px-3 py-2 text-sm text-destructive">
                    {errorMessage}
                  </p>
                )}
                <button
                  type="submit"
                  disabled={submitting || twoFaCode.length !== 6}
                  className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-full bg-primary text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-60"
                >
                  {submitting ? "Checking..." : "Verify code"}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPending2FaHint(null);
                    setTwoFaCode("");
                    setErrorMessage(null);
                  }}
                  className="text-sm text-muted-foreground hover:text-foreground"
                >
                  Back to password
                </button>
              </form>
            ) : (
              <div className="space-y-5">
                <form onSubmit={handlePasswordSubmit} className="space-y-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="username">{t("Username")}</Label>
                    <Input
                      id="username"
                      name="username"
                      type="text"
                      autoComplete="username"
                      placeholder="owner, staff1, learner1..."
                      required
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      disabled={submitting}
                      className="h-11 rounded-xl"
                    />
                  </div>

                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between">
                      <Label htmlFor="password">{t("Password")}</Label>
                      <Link
                        href="/forgot-password"
                        className="text-xs text-muted-foreground hover:text-foreground hover:underline"
                      >
                        {t("Forgot password?")}
                      </Link>
                    </div>
                    <Input
                      id="password"
                      name="password"
                      type="password"
                      autoComplete="current-password"
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      disabled={submitting}
                      className="h-11 rounded-xl"
                    />
                  </div>

                  {errorMessage && (
                    <p role="alert" className="rounded-xl bg-destructive/10 px-3 py-2 text-sm text-destructive">
                      {errorMessage}
                    </p>
                  )}

                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-full bg-primary text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-60"
                  >
                    <span>{submitting ? t("Logging in...") : t("Log in")}</span>
                    <ArrowRight className="size-4" />
                  </button>
                </form>

                <div className="relative flex items-center py-1">
                  <div className="flex-1 border-t" />
                  <span className="px-3 text-xs text-muted-foreground">{t("or")}</span>
                  <div className="flex-1 border-t" />
                </div>

                {googleClientId ? (
                  <GoogleSignIn
                    clientId={googleClientId}
                    onSignedIn={handleGoogleSignedIn}
                    onError={handleGoogleError}
                  />
                ) : (
                  <button
                    type="button"
                    onClick={handleGoogleClick}
                    className="inline-flex h-11 w-full items-center justify-center gap-2.5 rounded-full border border-input bg-background text-sm font-medium text-foreground transition-colors hover:bg-muted"
                  >
                    <GoogleIcon />
                    <span>{t("Continue with Google")}</span>
                  </button>
                )}

                {googleNotice && (
                  <p role="status" className="rounded-xl bg-muted px-3.5 py-2.5 text-xs text-muted-foreground">
                    {googleNotice}
                  </p>
                )}

                <div className="flex flex-wrap items-center justify-between gap-2 pt-2 text-sm text-muted-foreground">
                  <button
                    type="button"
                    onClick={() => setShowWhatsApp(true)}
                    className="hover:text-foreground hover:underline underline-offset-4"
                  >
                    {t("Use WhatsApp code instead")}
                  </button>
                  <Link href="/signup" className="font-medium text-foreground hover:underline underline-offset-4">
                    {t("Create account")}
                  </Link>
                </div>
              </div>
            )}
          </div>
        </section>

        {demoEnabled && (
          <section className="space-y-3 rounded-3xl border bg-card p-6">
            <div className="space-y-1">
              <h2 className="text-base font-semibold">{t("Try it as…")}</h2>
              <p className="text-xs text-muted-foreground">
                {t("One click logs you in as a sample person. No password needed.")}
              </p>
            </div>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {DEMO_ROLES.map((item) => (
                <button
                  key={item.role}
                  type="button"
                  disabled={demoBusy !== null}
                  onClick={() => handleDemoClick(item.role)}
                  className="flex flex-col items-start rounded-2xl border px-3.5 py-2.5 text-left transition-colors hover:border-foreground hover:bg-muted disabled:opacity-60"
                >
                  <span className="text-sm font-medium">
                    {demoBusy === item.role ? "..." : t(item.label)}
                  </span>
                  <span className="text-xs text-muted-foreground">{item.user}</span>
                </button>
              ))}
            </div>
          </section>
        )}
      </div>
    </main>
  );
}
