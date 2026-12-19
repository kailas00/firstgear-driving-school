"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowUpRight, CarFront } from "lucide-react";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

type Step = "details" | "otp" | "password";

export default function SignupPage() {
  const router = useRouter();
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
      await apiFetch("/api/auth/csrf");
      const res = await apiFetch<{ detail: string }>("/api/auth/signup/start", {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, phone, email }),
      });
      setMessage(res.detail);
      setStep("otp");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "We could not send the code. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  function handleCodeNext(e: React.FormEvent) {
    e.preventDefault();
    if (!/^\d{6}$/.test(code.trim())) {
      toast.error("Enter the 6-digit code from WhatsApp from WhatsApp.");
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
      toast.success("Welcome to FirstGear!");
      router.replace("/dashboard");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Sign up did not work. Please try again.");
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
            Sign up to learn
          </p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight">
            {step === "details" && "Create your account"}
            {step === "otp" && "Enter the code we sent"}
            {step === "password" && "Set your password"}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Step {step === "details" ? 1 : step === "otp" ? 2 : 3} of 3
          </p>

          {message && (
            <div className="mt-4 rounded-2xl bg-[#D6F24C]/35 px-4 py-3 text-sm">
              {message}
            </div>
          )}

          {step === "details" && (
            <form onSubmit={handleStart} className="mt-6 space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="full-name">Full name</Label>
                <Input
                  id="full-name"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Aarav Kulkarni"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="phone">Mobile number</Label>
                <Input
                  id="phone"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+91 98765 43210"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="email">Email (optional)</Label>
                <Input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                />
              </div>
              <Button
                type="submit"
                disabled={busy}
                className="w-full rounded-full bg-[#111111] text-white hover:bg-[#111111]/90"
              >
                {busy ? "Sending code..." : "Send WhatsApp code"}
                <ArrowUpRight className="ml-1 size-4" />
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
                  className="flex-1 rounded-full"
                  onClick={() => setStep("details")}
                >
                  Back
                </Button>
                <Button
                  type="submit"
                  className="flex-1 rounded-full bg-[#111111] text-white hover:bg-[#111111]/90"
                >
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
                  className="flex-1 rounded-full"
                  onClick={() => setStep("otp")}
                >
                  Back
                </Button>
                <Button
                  type="submit"
                  disabled={busy}
                  className="flex-1 rounded-full bg-[#111111] text-white hover:bg-[#111111]/90"
                >
                  {busy ? "Creating..." : "Create account"}
                </Button>
              </div>
            </form>
          )}

          <p className="mt-6 text-center text-sm text-muted-foreground">
            Already have an account?{" "}
            <Link href="/login" className="font-medium text-[#111111] underline">
              Log in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
