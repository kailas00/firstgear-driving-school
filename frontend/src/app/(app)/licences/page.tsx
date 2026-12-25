"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { Check } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

interface DeadlineItem {
  id: string;
  learner_name: string;
  stage: string;
  ll_number: string;
  ll_issued_on: string | null;
  test_eligible_from: string | null;
  ll_expires_on: string | null;
  dl_test_date?: string | null;
  days_left: number | null;
  latest_attempt?: {
    id: string;
    test_date: string;
    result: "PENDING" | "PASSED" | "FAILED";
  } | null;
}

type DeadlinesResponse = Record<
  "WAITING" | "ELIGIBLE" | "EXPIRING_SOON" | "EXPIRED",
  DeadlineItem[]
>;

const COLUMNS: readonly {
  key: keyof DeadlinesResponse;
  title: string;
  accent?: string;
}[] = [
  { key: "WAITING", title: "Waiting (30d)" },
  { key: "ELIGIBLE", title: "Eligible" },
  { key: "EXPIRING_SOON", title: "Expiring soon", accent: "bg-accent text-accent-foreground" },
  { key: "EXPIRED", title: "Expired", accent: "bg-destructive/15 text-destructive" },
];

function localToday() {
  const d = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function TestResultControls({ item }: { item: DeadlineItem }) {
  const qc = useQueryClient();
  const attempt = item.latest_attempt;
  const save = useMutation({
    mutationFn: (result: "PASSED" | "FAILED") =>
      apiFetch(`/api/licensing/test-attempts/${attempt?.id}/result`, {
        method: "POST",
        body: JSON.stringify({ result }),
      }),
    onSuccess: () => {
      toast.success("Test result saved.");
      qc.invalidateQueries({ queryKey: ["licensing-deadlines"] });
      qc.invalidateQueries({ queryKey: ["insights-summary"] });
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Could not save result."),
  });
  if (!attempt) return null;
  if (attempt.result !== "PENDING") {
    return (
      <Badge
        variant={attempt.result === "PASSED" ? "default" : "destructive"}
        className="mt-1 rounded-full text-[11px]"
      >
        Test {attempt.result === "PASSED" ? "passed" : "failed"} · {attempt.test_date}
      </Badge>
    );
  }
  if (attempt.test_date > localToday()) {
    return <p className="pt-1 text-[11px] text-muted-foreground">Test booked for {attempt.test_date}</p>;
  }
  const confirmSave = (result: "PASSED" | "FAILED") => {
    if (window.confirm(`Record ${item.learner_name}'s test on ${attempt.test_date} as ${result === "PASSED" ? "passed" : "failed"}?`)) {
      save.mutate(result);
    }
  };
  return (
    <div className="space-y-1 pt-1">
      <p className="text-[11px] text-muted-foreground">Test on {attempt.test_date}. How did it go?</p>
      <div className="flex gap-1.5">
        <Button size="sm" className="h-7 rounded-full px-3 text-xs" disabled={save.isPending} onClick={() => confirmSave("PASSED")}>
          Passed
        </Button>
        <Button size="sm" variant="outline" className="h-7 rounded-full px-3 text-xs" disabled={save.isPending} onClick={() => confirmSave("FAILED")}>
          Failed
        </Button>
      </div>
    </div>
  );
}

function LicencesContent() {
  const query = useQuery<DeadlinesResponse, ApiError>({
    queryKey: ["licensing-deadlines"],
    queryFn: () => apiFetch<DeadlinesResponse>("/api/licensing/deadlines"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">
          Licences
        </h1>
        <p className="text-sm text-muted-foreground">
          A learner can take the driving test from 30 days after their Learner&apos;s Licence, and before it runs out at 6 months.
        </p>
      </div>

      {query.isLoading ? (
        <Skeleton className="h-64 w-full rounded-3xl" />
      ) : query.isError || !query.data ? (
        <p className="rounded-3xl border border-destructive/30 bg-card p-6 text-sm text-destructive">
          {query.error?.message ?? "Could not load licence deadlines."}
        </p>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {COLUMNS.map((col) => {
            const items = query.data[col.key] ?? [];
            return (
              <Card key={col.key} className="rounded-3xl">
                <CardHeader className="flex flex-row items-center justify-between pb-3">
                  <CardTitle className="text-base">{col.title}</CardTitle>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-semibold tabular-nums ${
                      col.accent ?? "bg-muted text-muted-foreground"
                    }`}
                  >
                    {items.length}
                  </span>
                </CardHeader>
                <CardContent className="space-y-2.5">
                  {items.length === 0 ? (
                    <p className="text-xs text-muted-foreground">None</p>
                  ) : (
                    items.map((item) => (
                      <div
                        key={item.id}
                        className="space-y-1 rounded-2xl border bg-background p-3 text-sm"
                      >
                        <p className="font-medium">{item.learner_name}</p>
                        {item.ll_number && (
                          <p className="text-xs text-muted-foreground">
                            {item.ll_number}
                          </p>
                        )}
                        <div className="flex flex-wrap items-center gap-1.5 pt-1">
                          {item.days_left !== null && (
                            <Badge variant="outline" className="rounded-full text-[11px] tabular-nums">
                              {item.days_left < 0
                                ? `${Math.abs(item.days_left)}d overdue`
                                : `${item.days_left}d left`}
                            </Badge>
                          )}
                          {item.test_eligible_from && col.key === "WAITING" && (
                            <span className="text-[11px] text-muted-foreground">
                              Test from {item.test_eligible_from}
                            </span>
                          )}
                        </div>
                        <TestResultControls item={item} />
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}

const STEP_ORDER = ["DOCS_PENDING", "DOCS_COLLECTED", "LL_APPLIED", "LL_ISSUED", "TEST_BOOKED", "PASSED"];

const dateFmt = (iso: string | null | undefined) =>
  iso
    ? new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" }).format(new Date(iso))
    : null;

/** What a learner (or their parent) needs: where they are, and what happens next. */
function MyLicenceSteps() {
  const query = useQuery<DeadlinesResponse, ApiError>({
    queryKey: ["licensing-deadlines"],
    queryFn: () => apiFetch<DeadlinesResponse>("/api/licensing/deadlines"),
  });
  const records = query.data
    ? [...query.data.WAITING, ...query.data.ELIGIBLE, ...query.data.EXPIRING_SOON, ...query.data.EXPIRED]
    : [];
  const rec = records[0];
  const stage = rec?.stage ?? "DOCS_PENDING";
  const reached = stage === "FAILED" ? STEP_ORDER.indexOf("TEST_BOOKED") : STEP_ORDER.indexOf(stage);

  const steps = [
    {
      title: "Send your ID and address proof",
      detail: "Upload them on the Documents page. The school checks them.",
    },
    { title: "School checks your documents", detail: "Nothing to do. We'll tell you if a copy is unclear." },
    { title: "School applies for your Learner's licence", detail: "You'll get a date for the short online test at the RTO." },
    {
      title: "Learner's licence issued",
      detail: rec?.ll_issued_on
        ? `Issued ${dateFmt(rec.ll_issued_on)}${rec.ll_number ? ` · ${rec.ll_number}` : ""}. Valid till ${dateFmt(rec.ll_expires_on)}.`
        : "It's valid for 6 months. You can drive with an instructor and L-plates.",
    },
    {
      title: "Driving test at the RTO",
      detail: rec?.dl_test_date
        ? `Test on ${dateFmt(rec.dl_test_date)}. Bring your Learner's licence and ID.`
        : rec?.test_eligible_from
          ? `You can take it from ${dateFmt(rec.test_eligible_from)} (30 days after your Learner's licence).`
          : "Allowed from 30 days after your Learner's licence.",
    },
    { title: "Driving licence", detail: "It arrives by post a few weeks after you pass." },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Your licence steps</h1>
        <p className="text-sm text-muted-foreground">
          The school handles the RTO paperwork. Here&apos;s where you are and what comes next.
        </p>
      </div>
      {query.isLoading ? (
        <Skeleton className="h-64 w-full rounded-3xl" />
      ) : (
        <ol className="space-y-2.5">
          {stage === "FAILED" && (
            <li className="rounded-2xl border border-destructive/30 bg-destructive/10 p-4 text-sm">
              The last driving test didn&apos;t go through. The school will book another try with you.
            </li>
          )}
          {rec && rec.days_left !== null && rec.days_left <= 30 && stage !== "PASSED" && (
            <li className="rounded-2xl bg-accent p-4 text-sm font-medium text-accent-foreground">
              {rec.days_left < 0
                ? "Your Learner's licence has expired. Talk to the school about applying again."
                : `Your Learner's licence ends in ${rec.days_left} days. Take the driving test before then.`}
            </li>
          )}
          {steps.map((step, i) => {
            const done = i < reached || stage === "PASSED";
            const current = i === reached && stage !== "PASSED";
            return (
              <li
                key={step.title}
                className={`flex gap-3 rounded-2xl border p-4 ${current ? "border-foreground bg-card" : "bg-card/60"}`}
              >
                <span
                  className={`flex size-7 shrink-0 items-center justify-center rounded-full text-xs font-semibold ${
                    done ? "bg-accent text-accent-foreground" : current ? "bg-foreground text-background" : "bg-muted text-muted-foreground"
                  }`}
                >
                  {done ? <Check className="size-4" /> : i + 1}
                </span>
                <div>
                  <p className="text-sm font-semibold">
                    {step.title}
                    {current && <span className="ml-2 text-xs font-medium text-brand-olive">You are here</span>}
                  </p>
                  <p className="text-xs text-muted-foreground">{step.detail}</p>
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}

function LicencesByRole() {
  const { data: me } = useMe();
  if (me?.role === "LEARNER" || me?.role === "PARENT") return <MyLicenceSteps />;
  return <LicencesContent />;
}

export default function LicencesPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "LEARNER", "PARENT"]}>
      <LicencesByRole />
    </RequireRole>
  );
}
