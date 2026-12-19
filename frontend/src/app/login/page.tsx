"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowUpRight, CarFront } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import type { LoginPayload, Me } from "@/lib/types";
import { CodeInput } from "@/components/auth/code-input";
import { WhatsAppLogin } from "@/components/auth/whatsapp-login";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

const RATE_LIMIT_COPY = "Too many tries. Please wait a few minutes, then try again.";

type LoginResponse = Me | { otp_required: true; phone_hint: string };

export default function LoginPage() {
  const router = useRouter();
  const queryClient = useQueryClient();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [pending2FaHint, setPending2FaHint] = useState<string | null>(null);
  const [twoFaCode, setTwoFaCode] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handlePasswordSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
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
        setErrorMessage("We could not log you in. Please try again.");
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
        setErrorMessage("That code did not work. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-background p-4">
      <Card className="w-full max-w-sm rounded-3xl">
        <CardHeader className="space-y-2">
          <Link
            href="/"
            className="flex w-fit items-center gap-2 font-semibold tracking-tight text-foreground"
          >
            <CarFront className="size-5 text-brand-olive" />
            <span>FirstGear</span>
          </Link>
          <CardTitle className="text-2xl font-semibold tracking-tight">
            Sign in
          </CardTitle>
          <CardDescription>
            Use your password or a WhatsApp one-time code.
          </CardDescription>
        </CardHeader>

        <CardContent>
          <Tabs defaultValue="password">
            <TabsList>
              <TabsTrigger value="password">Password</TabsTrigger>
              <TabsTrigger value="whatsapp">WhatsApp</TabsTrigger>
            </TabsList>

            <TabsContent value="password">
              {pending2FaHint ? (
                <form onSubmit={handle2FaSubmit} className="space-y-4">
                  <p className="rounded-2xl bg-accent/45 px-3.5 py-2.5 text-sm text-foreground">
                    We sent a code to{" "}
                    <span className="font-semibold tabular-nums">
                      {pending2FaHint}
                    </span>{" "}
                    on WhatsApp.
                  </p>

                  <CodeInput
                    id="staff-2fa-code"
                    value={twoFaCode}
                    onChange={setTwoFaCode}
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
                    disabled={submitting || twoFaCode.length !== 6}
                    className="inline-flex w-full items-center justify-center gap-2.5 rounded-full bg-primary py-2.5 pl-5 pr-2.5 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-60"
                  >
                    <span>{submitting ? "Verifying..." : "Verify code"}</span>
                    <span className="inline-flex size-6 items-center justify-center rounded-full bg-white text-primary">
                      <ArrowUpRight className="size-3.5" />
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => {
                      setPending2FaHint(null);
                      setTwoFaCode("");
                      setErrorMessage(null);
                    }}
                    className="text-xs text-muted-foreground hover:text-foreground"
                  >
                    Back to password
                  </button>
                </form>
              ) : (
                <form onSubmit={handlePasswordSubmit} className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="username">Username</Label>
                    <Input
                      id="username"
                      name="username"
                      type="text"
                      autoComplete="username"
                      required
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      disabled={submitting}
                      className="h-11 rounded-xl"
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="password">Password</Label>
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
                    <span>{submitting ? "Signing in..." : "Sign in"}</span>
                    <span className="inline-flex size-6 items-center justify-center rounded-full bg-white text-primary">
                      <ArrowUpRight className="size-3.5" />
                    </span>
                  </button>
                </form>
              )}
            </TabsContent>

            <TabsContent value="whatsapp">
              <WhatsAppLogin />
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>
    </main>
  );
}
