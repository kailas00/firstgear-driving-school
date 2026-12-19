"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowUpRight } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import type { Me } from "@/lib/types";
import { CodeInput } from "@/components/auth/code-input";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const RATE_LIMIT_COPY = "Too many tries. Please wait a few minutes.";

export function WhatsAppLogin() {
  const router = useRouter();
  const queryClient = useQueryClient();

  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [sentMessage, setSentMessage] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState(0);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = window.setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [cooldown]);

  async function requestCode() {
    setErrorMessage(null);
    setSubmitting(true);
    try {
      await apiFetch("/api/auth/csrf");
      const res = await apiFetch<{ detail: string }>("/api/auth/otp/request", {
        method: "POST",
        body: JSON.stringify({ phone: phone.trim() }),
      });
      setSentMessage(res.detail);
      setCooldown(30);
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorMessage(error.status === 429 ? RATE_LIMIT_COPY : error.message);
      } else {
        setErrorMessage("Unable to send code. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRequestSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await requestCode();
  }

  async function handleVerifySubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setSubmitting(true);
    try {
      await apiFetch("/api/auth/csrf");
      const me = await apiFetch<Me>("/api/auth/otp/verify", {
        method: "POST",
        body: JSON.stringify({ phone: phone.trim(), code }),
      });
      queryClient.setQueryData(["me"], me);
      router.replace("/dashboard");
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorMessage(error.status === 429 ? RATE_LIMIT_COPY : error.message);
      } else {
        setErrorMessage("Unable to verify code. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (sentMessage) {
    return (
      <form onSubmit={handleVerifySubmit} className="space-y-4">
        <p className="rounded-2xl bg-accent/45 px-3.5 py-2.5 text-sm text-foreground">
          {sentMessage}
        </p>

        <CodeInput
          id="wa-otp-code"
          value={code}
          onChange={setCode}
          disabled={submitting}
        />

        {errorMessage && (
          <p
            role="alert"
            className="rounded-xl border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
          >
            {errorMessage}
          </p>
        )}

        <button
          type="submit"
          disabled={submitting || code.length !== 6}
          className="inline-flex w-full items-center justify-center gap-2.5 rounded-full bg-primary py-2.5 pl-5 pr-2.5 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-60"
        >
          <span>{submitting ? "Verifying..." : "Verify and sign in"}</span>
          <span className="inline-flex size-6 items-center justify-center rounded-full bg-white text-primary">
            <ArrowUpRight className="size-3.5" />
          </span>
        </button>

        <div className="flex items-center justify-between text-xs text-muted-foreground">
          <button
            type="button"
            className="hover:text-foreground"
            onClick={() => {
              setSentMessage(null);
              setCode("");
              setErrorMessage(null);
            }}
          >
            Change number
          </button>
          <button
            type="button"
            disabled={cooldown > 0 || submitting}
            onClick={requestCode}
            className="font-medium text-foreground hover:underline disabled:text-muted-foreground disabled:no-underline"
          >
            {cooldown > 0 ? `Resend in ${cooldown}s` : "Resend code"}
          </button>
        </div>
      </form>
    );
  }

  return (
    <form onSubmit={handleRequestSubmit} className="space-y-4">
      <div className="space-y-2">
        <Label htmlFor="wa-phone">WhatsApp mobile number</Label>
        <Input
          id="wa-phone"
          name="phone"
          type="tel"
          inputMode="tel"
          autoComplete="tel"
          required
          placeholder="98765 43210"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
          disabled={submitting}
          className="h-11 rounded-xl"
        />
      </div>

      {errorMessage && (
        <p
          role="alert"
          className="rounded-xl border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
        >
          {errorMessage}
        </p>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="inline-flex w-full items-center justify-center gap-2.5 rounded-full bg-primary py-2.5 pl-5 pr-2.5 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-60"
      >
        <span>{submitting ? "Sending..." : "Send code"}</span>
        <span className="inline-flex size-6 items-center justify-center rounded-full bg-white text-primary">
          <ArrowUpRight className="size-3.5" />
        </span>
      </button>
    </form>
  );
}
