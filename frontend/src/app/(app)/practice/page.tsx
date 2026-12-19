"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Clock, XCircle } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import DriveIQClient from "@/components/driveiq/DriveIQClient";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface Question {
  id: string;
  text: string;
  options: string[];
  category: string;
}

interface SessionStart {
  session_id: string;
  started_at: string;
  time_limit_seconds: number;
  questions: Question[];
}

interface SubmitResult {
  score: number;
  total: number;
  percent: number;
  passed: boolean;
  label: string;
  by_category: Record<string, { correct: number; total: number }>;
  review: {
    question_id: string;
    text: string;
    options: string[];
    chosen_index: number | null;
    correct_index: number;
    correct: boolean;
  }[];
}

interface ReadinessResponse {
  score: number | null;
  label: string;
  mock_avg_pct: number | null;
  skill_avg: number | null;
  note: string;
}

function PracticeContent() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const isLearner = me?.role === "LEARNER";

  const [tab, setTab] = useState<"driveiq" | "mock">("driveiq");
  const [session, setSession] = useState<SessionStart | null>(null);
  const [idx, setIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [result, setResult] = useState<SubmitResult | null>(null);

  const readinessQuery = useQuery<ReadinessResponse, ApiError>({
    queryKey: ["practice-readiness-me"],
    queryFn: () => apiFetch<ReadinessResponse>("/api/practice/readiness/me"),
    enabled: isLearner,
  });

  useEffect(() => {
    if (!session || result || secondsLeft <= 0) return;
    const t = window.setTimeout(() => setSecondsLeft((s) => s - 1), 1000);
    return () => window.clearTimeout(t);
  }, [session, result, secondsLeft]);

  const startMutation = useMutation<SessionStart, ApiError, void>({
    mutationFn: () => apiFetch<SessionStart>("/api/practice/tests", { method: "POST" }),
    onSuccess: (data) => {
      setSession(data);
      setIdx(0);
      setAnswers({});
      setResult(null);
      setSecondsLeft(data.time_limit_seconds);
    },
    onError: (err) => toast.error(err.message),
  });

  const submitMutation = useMutation<SubmitResult, ApiError, void>({
    mutationFn: () => {
      if (!session) throw new Error("No active test");
      return apiFetch<SubmitResult>(`/api/practice/tests/${session.session_id}/submit`, {
        method: "POST",
        body: JSON.stringify({
          answers: session.questions.map((q) => ({
            question_id: q.id,
            chosen_index: answers[q.id] ?? null,
          })),
        }),
      });
    },
    onSuccess: (data) => {
      setResult(data);
      qc.invalidateQueries({ queryKey: ["practice-readiness-me"] });
    },
    onError: (err) => toast.error(err.message),
  });

  const currentQ = session?.questions[idx];
  const mins = Math.floor(secondsLeft / 60);
  const secs = secondsLeft % 60;

  return (
    <div className={tab === "driveiq" ? "mx-auto max-w-6xl space-y-5" : "mx-auto max-w-2xl space-y-6"}>
      <div className="space-y-4">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Practice</h1>
          <p className="text-sm text-muted-foreground">
            Start with the interactive road-scenario quiz, or switch to the timed RTO mock test.
          </p>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <button
            type="button"
            onClick={() => setTab("driveiq")}
            className={`group flex items-center gap-4 rounded-3xl border p-4 text-left transition-all ${
              tab === "driveiq"
                ? "border-primary bg-primary text-primary-foreground shadow-sm"
                : "border-border bg-card hover:border-foreground/30"
            }`}
          >
            <div className="relative h-16 w-24 shrink-0 overflow-hidden rounded-2xl border bg-[#dff5ff]">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/driveiq/street.svg"
                alt=""
                className="h-full w-full object-cover"
              />
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/driveiq/car.svg"
                alt=""
                className="absolute bottom-1 left-4 h-7 w-auto"
              />
            </div>
            <div className="min-w-0 flex-1 space-y-1">
              <div className="flex items-center gap-2">
                <span className="font-semibold tracking-tight">Interactive Road Quiz</span>
                <span className="rounded-full bg-accent px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-accent-foreground">
                  Featured
                </span>
              </div>
              <p
                className={`text-xs ${
                  tab === "driveiq" ? "text-primary-foreground/80" : "text-muted-foreground"
                }`}
              >
                Animated Indian road scenarios &amp; decision cues
              </p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => setTab("mock")}
            className={`group flex items-center gap-4 rounded-3xl border p-4 text-left transition-all ${
              tab === "mock"
                ? "border-primary bg-primary text-primary-foreground shadow-sm"
                : "border-border bg-card hover:border-foreground/30"
            }`}
          >
            <div className="flex h-16 w-24 shrink-0 items-center justify-center rounded-2xl border bg-accent/50 text-foreground">
              <svg viewBox="0 0 64 48" className="h-12 w-16" aria-hidden="true">
                <polygon
                  points="32,4 56,42 8,42"
                  fill="#ffffff"
                  stroke="#dc2626"
                  strokeWidth="4"
                  strokeLinejoin="round"
                />
                <rect x="30" y="18" width="4" height="12" rx="2" fill="#111827" />
                <circle cx="32" cy="35" r="2.2" fill="#111827" />
              </svg>
            </div>
            <div className="min-w-0 flex-1 space-y-1">
              <span className="block font-semibold tracking-tight">RTO Mock Test</span>
              <p
                className={`text-xs ${
                  tab === "mock" ? "text-primary-foreground/80" : "text-muted-foreground"
                }`}
              >
                Timed 20-question licence &amp; traffic rules test
              </p>
            </div>
          </button>
        </div>
      </div>

      {tab === "driveiq" ? (
        <div className="overflow-hidden rounded-3xl border shadow-sm">
          <DriveIQClient />
        </div>
      ) : (
        <>

      {isLearner && readinessQuery.data && (
        <Card className="rounded-3xl bg-accent/50">
          <CardContent className="flex items-center justify-between pt-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-brand-olive">
                Test readiness score
              </p>
              <p className="mt-1 text-2xl font-semibold">
                {readinessQuery.data.label}
              </p>
              {readinessQuery.data.note && (
                <p className="text-xs text-muted-foreground">
                  {readinessQuery.data.note}
                </p>
              )}
            </div>
            <span className="text-4xl font-semibold tabular-nums">
              {readinessQuery.data.score !== null
                ? `${Math.round(readinessQuery.data.score)}`
                : "—"}
            </span>
          </CardContent>
        </Card>
      )}

      {result ? (
        <Card className="rounded-3xl">
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              <span>{result.label}</span>
              <Badge
                variant={result.passed ? "default" : "destructive"}
                className="rounded-full"
              >
                {result.score} / {result.total} ({result.percent}%)
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-2">
              {Object.entries(result.by_category).map(([cat, stats]) => (
                <span
                  key={cat}
                  className="rounded-full bg-muted px-3 py-1 text-xs font-medium"
                >
                  {cat}: {stats.correct}/{stats.total}
                </span>
              ))}
            </div>

            <div className="space-y-2.5">
              {result.review
                .filter((r) => !r.correct)
                .map((r) => (
                  <div
                    key={r.question_id}
                    className="space-y-1 rounded-2xl border border-destructive/30 bg-background p-3 text-sm"
                  >
                    <p className="flex items-start gap-2 font-medium">
                      <XCircle className="mt-0.5 size-4 shrink-0 text-destructive" />
                      <span>{r.text}</span>
                    </p>
                    <p className="flex items-center gap-1.5 text-xs text-brand-olive">
                      <CheckCircle2 className="size-3.5" />
                      <span>Correct: {r.options[r.correct_index]}</span>
                    </p>
                  </div>
                ))}
            </div>

            <Button
              className="rounded-full"
              onClick={() => startMutation.mutate()}
              disabled={startMutation.isPending}
            >
              Take another test
            </Button>
          </CardContent>
        </Card>
      ) : session && currentQ ? (
        <Card className="rounded-3xl">
          <CardHeader className="space-y-2">
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>
                Question {idx + 1} of {session.questions.length} · {currentQ.category}
              </span>
              <span className="inline-flex items-center gap-1 font-medium tabular-nums text-foreground">
                <Clock className="size-3.5" />
                {mins}:{secs.toString().padStart(2, "0")}
              </span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
              <div
                className="h-full rounded-full bg-brand-olive transition-all"
                style={{
                  width: `${Math.round(((idx + 1) / session.questions.length) * 100)}%`,
                }}
              />
            </div>
            <CardTitle className="pt-2 text-lg leading-snug">
              {currentQ.text}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {currentQ.options.map((opt, optIdx) => {
              const selected = answers[currentQ.id] === optIdx;
              return (
                <button
                  key={opt}
                  type="button"
                  onClick={() =>
                    setAnswers((prev) => ({ ...prev, [currentQ.id]: optIdx }))
                  }
                  className={`w-full rounded-2xl border px-4 py-3 text-left text-sm transition-colors ${
                    selected
                      ? "border-primary bg-primary text-primary-foreground"
                      : "border-border bg-background hover:border-foreground/30"
                  }`}
                >
                  {opt}
                </button>
              );
            })}

            <div className="flex items-center justify-between pt-3">
              <Button
                variant="outline"
                className="rounded-full"
                disabled={idx === 0}
                onClick={() => setIdx((i) => Math.max(0, i - 1))}
              >
                Previous
              </Button>
              {idx < session.questions.length - 1 ? (
                <Button
                  className="rounded-full"
                  onClick={() => setIdx((i) => i + 1)}
                >
                  Next
                </Button>
              ) : (
                <Button
                  className="rounded-full"
                  disabled={submitMutation.isPending}
                  onClick={() => submitMutation.mutate()}
                >
                  {submitMutation.isPending ? "Grading..." : "Submit test"}
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      ) : (
        <Card className="rounded-3xl">
          <CardContent className="space-y-4 py-10 text-center">
            <h2 className="text-xl font-semibold">15-question RTO mock test</h2>
            <p className="mx-auto max-w-md text-sm text-muted-foreground">
              10 minutes · 60% (9/15) to pass · Balanced across signs, rules,
              and safety.
            </p>
            {isLearner ? (
              <Button
                className="rounded-full"
                disabled={startMutation.isPending}
                onClick={() => startMutation.mutate()}
              >
                {startMutation.isPending ? "Starting..." : "Start mock test"}
              </Button>
            ) : (
              <p className="text-xs text-muted-foreground">
                Learners can start mock tests directly from their account.
              </p>
            )}
          </CardContent>
        </Card>
      )}
        </>
      )}
    </div>
  );
}

export default function PracticePage() {
  return (
    <RequireRole roles={["LEARNER", "PARENT", "STAFF", "OWNER", "INSTRUCTOR"]}>
      <PracticeContent />
    </RequireRole>
  );
}
