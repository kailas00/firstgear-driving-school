"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, CarFront } from "lucide-react";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { LanguageSwitcher, useT } from "@/lib/i18n";

type Step = "details" | "otp" | "password";

export default function SignupPage() {
  const router = useRouter();
  const t = useT();
  const [step, setStep] = useState<Step>("details");
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function handleStart(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const res = await apiFetch<{ detail: string }>("/api/auth/signup/start", {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, phone, email }),
      });
      setMessage(res.detail);
      setStep("otp");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not send code.");
    } finally {
      setBusy(false);
    }
  }

  function handleCodeNext(e: React.FormEvent) {
    e.preventDefault();
    if (!/^\d{6}$/.test(code.trim())) {
      toast.error("Enter the 6-digit code sent to your WhatsApp.");
      return;
    }
    setStep("password");
  }

  async function handleVerify(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await apiFetch("/api/auth/signup/verify", {
        method: "POST",
        body: JSON.stringify({ phone, code: code.trim(), password }),
      });
      toast.success("Account created.");
      router.replace("/dashboard");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Sign-up failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-background px-4 py-10 text-foreground">
      <div className="mx-auto max-w-md space-y-6">
        <div className="flex items-center justify-between">
          <Link href="/" className="inline-flex items-center gap-2 text-lg font-semibold tracking-tight">
            <CarFront className="size-5 text-brand-olive" />
            <span>FirstGear</span>
          </Link>
          <LanguageSwitcher />
        </div>

        <div className="rounded-3xl border bg-card p-6 sm:p-8">
          <h1 className="text-3xl font-semibold tracking-tight">
            {step === "details" && t("Create account")}
            {step === "otp" && "Enter code"}
            {step === "password" && "Set password"}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Step {step === "details" ? 1 : step === "otp" ? 2 : 3} of 3
          </p>

          {message && (
            <div className="mt-4 rounded-2xl bg-accent/35 px-4 py-3 text-sm text-foreground">
              {message}
            </div>
          )}

          {step === "details" && (
            <form onSubmit={handleStart} className="mt-6 space-y-4">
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
                <Label htmlFor="phone">{t("Mobile number")}</Label>
                <Input
                  id="phone"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+91 98765 43210"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="email">{t("Email (optional)")}</Label>
                <Input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                />
              </div>
              <Button type="submit" disabled={busy} className="h-11 w-full rounded-full">
                {busy ? "..." : t("Send WhatsApp code")}
                <ArrowRight className="ml-1 size-4" />
              </Button>
            </form>
          )}

          {step === "otp" && (
            <form onSubmit={handleCodeNext} className="mt-6 space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="otp">6-digit code</Label>
                <Input
                  id="otp"
                  required
                  inputMode="numeric"
                  maxLength={6}
                  value={code}
                  onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
                  placeholder="123456"
                  className="text-center text-xl tracking-[0.4em]"
                />
              </div>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="outline"
                  className="h-11 flex-1 rounded-full"
                  onClick={() => setStep("details")}
                >
                  Back
                </Button>
                <Button type="submit" className="h-11 flex-1 rounded-full">
                  Continue
                </Button>
              </div>
            </form>
          )}

          {step === "password" && (
            <form onSubmit={handleVerify} className="mt-6 space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="password">Password</Label>
                <Input
                  id="password"
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="At least 8 characters"
                />
              </div>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="outline"
                  className="h-11 flex-1 rounded-full"
                  onClick={() => setStep("otp")}
                >
                  Back
                </Button>
                <Button type="submit" disabled={busy} className="h-11 flex-1 rounded-full">
                  {busy ? "Creating..." : "Create account"}
                </Button>
              </div>
            </form>
          )}

          <p className="mt-6 text-center text-sm text-muted-foreground">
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
