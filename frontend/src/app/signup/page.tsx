"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight } from "lucide-react";
import { FirstGearLogo } from "@/components/firstgear-logo";
import { BackHomeLink } from "@/components/back-home-link";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import type { Me } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { LanguageSwitcher, useT } from "@/lib/i18n";

export default function SignupPage() {
  const router = useRouter();
  const t = useT();
  const qc = useQueryClient();

  const [fullName, setFullName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    try {
      await apiFetch("/api/auth/csrf");
      const me = await apiFetch<Me>("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          full_name: fullName.trim(),
          username: username.trim(),
          email: email.trim(),
          password,
        }),
      });
      qc.setQueryData(["me"], me);
      toast.success("Account created.");
      router.replace("/dashboard");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not create account.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-background px-4 py-10 text-foreground">
      <div className="mx-auto max-w-md space-y-6">
        <BackHomeLink />
        <div className="flex items-center justify-between">
          <Link href="/" className="inline-flex items-center">
            <FirstGearLogo />
          </Link>
          <LanguageSwitcher />
        </div>

        <div className="rounded-3xl border bg-card p-6 sm:p-8">
          <h1 className="text-3xl font-semibold tracking-tight">{t("Create account")}</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {t("Pick a username and password to start learning.")}
          </p>
          <p className="mt-2 rounded-2xl bg-accent/40 px-3 py-2 text-xs font-medium">
            {t("You pay after we set up your course. We will call you first.")}
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="full-name">{t("Full name")}</Label>
              <Input
                id="full-name"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Aarav Kulkarni"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="username">{t("Username")}</Label>
              <Input
                id="username"
                required
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="aarav_k"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="email">{t("Email (for lesson reminders)")}</Label>
              <Input
                id="email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="aarav@example.com"
              />
              <p className="text-xs text-muted-foreground">
                {t("Add it now or later under Your account. We will send a confirm link.")}
              </p>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="password">{t("Password (8+ characters)")}</Label>
              <Input
                id="password"
                type="password"
                autoComplete="new-password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
            <Button type="submit" disabled={busy} className="h-11 w-full rounded-full">
              <span>{busy ? t("Creating...") : t("Create account")}</span>
              <ArrowRight className="ml-2 size-4" />
            </Button>
          </form>

          <p className="mt-5 text-center text-sm text-muted-foreground">
            {t("Already have an account?")}{" "}
            <Link href="/login" className="font-medium text-foreground underline underline-offset-4">
              {t("Log in")}
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
