"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CarFront } from "lucide-react";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export default function ForgotPasswordPage() {
  const router = useRouter();
  const [step, setStep] = useState<"phone" | "confirm">("phone");
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleStart(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await apiFetch<{ detail: string }>("/api/auth/password-reset/start", {
        method: "POST",
        body: JSON.stringify({ phone }),
      });
      setMessage(res.detail);
      setStep("confirm");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not send code.");
    } finally {
      setBusy(false);
    }
  }

  async function handleConfirm(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await apiFetch("/api/auth/password-reset/confirm", {
        method: "POST",
        body: JSON.stringify({
          phone,
          code: code.trim(),
          new_password: newPassword,
        }),
      });
      toast.success("Password updated. Please sign in.");
      router.replace("/login");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Reset failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F6F4EE] px-4 py-10 text-[#111111]">
      <div className="mx-auto max-w-md space-y-6">
        <Link href="/" className="inline-flex items-center gap-2 text-lg font-semibold">
          <CarFront className="size-5 text-[#3F5A0E]" />
          <span>FirstGear</span>
        </Link>

        <div className="rounded-3xl border bg-white p-6 shadow-xs sm:p-8">
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#3F5A0E]">
            Account recovery
          </p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight">Reset password</h1>

          {message && (
            <div className="mt-4 rounded-2xl bg-[#D6F24C]/35 px-4 py-3 text-sm">
              {message}
            </div>
          )}

          {step === "phone" ? (
            <form onSubmit={handleStart} className="mt-6 space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="phone">Registered mobile number</Label>
                <Input
                  id="phone"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+91 98765 43210"
                />
              </div>
              <Button
                type="submit"
                disabled={busy}
                className="w-full rounded-full bg-[#111111] text-white hover:bg-[#111111]/90"
              >
                {busy ? "Sending..." : "Send reset code"}
              </Button>
            </form>
          ) : (
            <form onSubmit={handleConfirm} className="mt-6 space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="code">6-digit code</Label>
                <Input
                  id="code"
                  required
                  inputMode="numeric"
                  maxLength={6}
                  value={code}
                  onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="new-password">New password</Label>
                <Input
                  id="new-password"
                  type="password"
                  required
                  minLength={8}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                />
              </div>
              <Button
                type="submit"
                disabled={busy}
                className="w-full rounded-full bg-[#111111] text-white hover:bg-[#111111]/90"
              >
                {busy ? "Updating..." : "Set new password"}
              </Button>
            </form>
          )}

          <p className="mt-6 text-center text-sm text-muted-foreground">
            <Link href="/login" className="underline">
              Back to login
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
