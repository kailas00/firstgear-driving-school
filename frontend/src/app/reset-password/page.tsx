"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { toast } from "sonner";
import { FirstGearLogo } from "@/components/firstgear-logo";
import { BackHomeLink } from "@/components/back-home-link";
import { ApiError, apiFetch } from "@/lib/api";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useT } from "@/lib/i18n";

function ResetForm() {
  const t = useT();
  const router = useRouter();
  const token = useSearchParams().get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    if (password.length < 8) {
      setErrorMessage("Use at least 8 characters.");
      return;
    }
    if (password !== confirm) {
      setErrorMessage("The two passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      await apiFetch("/api/auth/password-reset/confirm", {
        method: "POST",
        body: JSON.stringify({ token, new_password: password }),
      });
      setDone(true);
      toast.success(t("Password updated. You can now sign in."));
      setTimeout(() => router.replace("/login"), 2000);
    } catch (error) {
      setErrorMessage(
        error instanceof ApiError
          ? error.message
          : "Could not set the new password. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  }

  const linkClass =
    "inline-flex h-11 w-full items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90";

  if (!token) {
    return (
      <div className="space-y-4">
        <p className="text-sm text-muted-foreground">
          {t("This reset link is not complete. Ask for a new one.")}
        </p>
        <Link href="/forgot-password" className={linkClass}>
          {t("Get a new reset link")}
        </Link>
      </div>
    );
  }

  if (done) {
    return (
      <div className="space-y-4">
        <p role="status" className="rounded-2xl border bg-accent/40 p-4 text-sm">
          {t("Password updated. You can now sign in.")}
        </p>
        <Link href="/login" className={linkClass}>
          {t("Go to log in")}
        </Link>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="space-y-2">
        <Label htmlFor="new-password">{t("New password")}</Label>
        <Input
          id="new-password"
          type="password"
          autoComplete="new-password"
          minLength={8}
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor="confirm-password">{t("Confirm new password")}</Label>
        <Input
          id="confirm-password"
          type="password"
          autoComplete="new-password"
          minLength={8}
          required
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
        />
      </div>
      {errorMessage ? (
        <div role="alert" className="space-y-2 text-sm text-destructive">
          <p>{errorMessage}</p>
          <Link href="/forgot-password" className="underline">
            {t("Get a new reset link")}
          </Link>
        </div>
      ) : null}
      <button
        type="submit"
        disabled={submitting}
        className={`${linkClass} disabled:opacity-60`}
      >
        {submitting ? t("Saving...") : t("Set new password")}
      </button>
    </form>
  );
}

export default function ResetPasswordPage() {
  const t = useT();
  return (
    <div className="min-h-screen bg-background px-4 py-10 text-foreground">
      <div className="mx-auto max-w-md space-y-6">
        <BackHomeLink />
        <Link href="/" className="inline-flex items-center">
          <FirstGearLogo />
        </Link>
        <div className="space-y-4 rounded-3xl border bg-card p-6 sm:p-8">
          <h1 className="text-3xl font-semibold tracking-tight">{t("Set a new password")}</h1>
          <Suspense fallback={null}>
            <ResetForm />
          </Suspense>
        </div>
      </div>
    </div>
  );
}
