"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { FirstGearLogo } from "@/components/firstgear-logo";
import { BackHomeLink } from "@/components/back-home-link";
import { ApiError, apiFetch } from "@/lib/api";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useT } from "@/lib/i18n";

export default function ForgotPasswordPage() {
  const t = useT();
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [sent, setSent] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setSubmitting(true);
    try {
      await apiFetch("/api/auth/password-reset/start", {
        method: "POST",
        body: JSON.stringify({ email: email.trim() }),
      });
      setSent(true);
    } catch (error) {
      setErrorMessage(
        error instanceof ApiError
          ? error.message
          : "Could not send the link. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-background px-4 py-10 text-foreground">
      <div className="mx-auto max-w-md space-y-6">
        <BackHomeLink />
        <Link href="/" className="inline-flex items-center">
          <FirstGearLogo />
        </Link>

        <div className="space-y-4 rounded-3xl border bg-card p-6 sm:p-8">
          <h1 className="text-3xl font-semibold tracking-tight">{t("Reset password")}</h1>
          <p className="text-sm text-muted-foreground">
            {t("Type the email on your account. We will send you a link to set a new password.")}
          </p>

          {sent ? (
            <p role="status" className="rounded-2xl border bg-accent/40 p-4 text-sm">
              {t("If that email has an account, we sent a reset link. Check your inbox and spam.")}
            </p>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="email">{t("Email")}</Label>
                <Input
                  id="email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
              {errorMessage ? (
                <p role="alert" className="text-sm text-destructive">
                  {errorMessage}
                </p>
              ) : null}
              <button
                type="submit"
                disabled={submitting || !email.trim()}
                className="inline-flex h-11 w-full items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-60"
              >
                {submitting ? t("Sending...") : t("Send reset link")}
              </button>
            </form>
          )}

          <p className="text-xs text-muted-foreground">
            {t("No email on your account? Ask the school desk to reset it, or sign in with Google.")}
          </p>
          <Link
            href="/login"
            className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-full border text-sm font-semibold transition-colors hover:bg-accent"
          >
            <ArrowLeft className="size-4" />
            <span>{t("Back to log in")}</span>
          </Link>
        </div>
      </div>
    </div>
  );
}
