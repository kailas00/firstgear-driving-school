"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

interface Option {
  id: string;
  new_start: string;
  new_vehicle: string;
  new_instructor: string;
  score: number;
  reasons: string[];
  stale: boolean;
}

interface Plan {
  id: string;
  about: string;
  reason: string;
  status: "DRAFT" | "APPROVED" | "CANCELLED";
  created_at: string;
  lessons?: { lesson_id: string; learner_name: string; start: string; options: Option[] }[];
}

const WHY: Record<string, string> = {
  BREAKDOWN: "broke down",
  MAINTENANCE: "is in for service",
  SICK: "is sick",
  LEAVE: "is on leave",
};

const when = (iso: string) =>
  new Date(iso).toLocaleString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
  });

/** The best option still free, or nothing. Options arrive best first. */
const best = (options: Option[]) => options.find((o) => !o.stale)?.id ?? "";

function PlanCard({ plan }: { plan: Plan }) {
  const qc = useQueryClient();
  const [picked, setPicked] = useState<Record<string, string>>({});
  const { data, isLoading } = useQuery<Plan, ApiError>({
    queryKey: ["recovery-plan", plan.id],
    queryFn: () => apiFetch<Plan>(`/api/recovery/plans/${plan.id}`),
  });
  const lessons = data?.lessons ?? [];
  const choices = Object.fromEntries(
    lessons.map((l) => [l.lesson_id, picked[l.lesson_id] ?? best(l.options)]).filter(([, c]) => c)
  );
  const undecided = lessons.length - Object.keys(choices).length;

  const save = useMutation({
    mutationFn: () =>
      apiFetch(`/api/recovery/plans/${plan.id}/approve`, { method: "POST", body: JSON.stringify({ choices }) }),
    onSuccess: () => {
      toast.success("Saved. Everyone has been told.");
      qc.invalidateQueries();
    },
    onError: (err: ApiError) => {
      toast.error(err.message);
      setPicked({});
      qc.invalidateQueries({ queryKey: ["recovery-plan", plan.id] });
    },
  });

  return (
    <section className="space-y-4 rounded-3xl border bg-card p-5 sm:p-6">
      <h2 className="text-lg font-semibold">
        {plan.about} {WHY[plan.reason] ?? "is not available"}
      </h2>
      {isLoading && <Skeleton className="h-24 w-full rounded-2xl" />}
      {data && lessons.length === 0 && (
        <p className="text-sm text-muted-foreground">Every lesson here has a new time already.</p>
      )}
      {lessons.map((l) => (
        <fieldset key={l.lesson_id} className="space-y-2 border-t pt-4">
          <legend className="sr-only">{l.learner_name}</legend>
          <p className="text-sm">
            <span className="font-semibold">{l.learner_name}</span>{" "}
            <span className="text-muted-foreground">was {when(l.start)}</span>
          </p>
          {!best(l.options) && (
            <p className="text-sm text-muted-foreground">
              No free time close by. Cancel it, or move it yourself from Schedule.
            </p>
          )}
          <div className="grid gap-2 md:grid-cols-2">
            {l.options.map((o) => (
              <label
                key={o.id}
                className={cn(
                  "flex items-start gap-3 rounded-2xl border p-3 text-sm",
                  o.stale ? "opacity-50" : "cursor-pointer",
                  choices[l.lesson_id] === o.id && "border-foreground bg-muted/50"
                )}
              >
                <input
                  type="radio"
                  className="mt-1"
                  name={l.lesson_id}
                  disabled={o.stale}
                  checked={choices[l.lesson_id] === o.id}
                  onChange={() => setPicked((p) => ({ ...p, [l.lesson_id]: o.id }))}
                />
                <span>
                  <span className="font-medium">{when(o.new_start)}</span>
                  {o.id === best(l.options) && (
                    <Badge className="ml-2 bg-accent text-accent-foreground">Best fit</Badge>
                  )}
                  <span className="block text-muted-foreground">
                    {o.new_instructor}, {o.new_vehicle}
                  </span>
                  <span className="block text-xs text-muted-foreground">
                    {o.stale ? "Taken since" : o.reasons.join(", ")}
                  </span>
                </span>
              </label>
            ))}
            <label
              className={cn(
                "flex cursor-pointer items-center gap-3 rounded-2xl border p-3 text-sm",
                choices[l.lesson_id] === "cancel" && "border-destructive"
              )}
            >
              <input
                type="radio"
                name={l.lesson_id}
                checked={choices[l.lesson_id] === "cancel"}
                onChange={() => setPicked((p) => ({ ...p, [l.lesson_id]: "cancel" }))}
              />
              Cancel it and give the hours back
            </label>
          </div>
        </fieldset>
      ))}
      {lessons.length > 0 && (
        <div className="flex flex-wrap items-center justify-end gap-3 border-t pt-4">
          {undecided > 0 && (
            <p className="text-sm text-muted-foreground">{undecided} still to decide</p>
          )}
          <Button className="rounded-full" disabled={undecided > 0 || save.isPending} onClick={() => save.mutate()}>
            {save.isPending ? "Saving..." : "Save and tell everyone"}
          </Button>
        </div>
      )}
    </section>
  );
}

function LessonsToMove() {
  const { data: plans, isLoading, error } = useQuery<Plan[], ApiError>({
    queryKey: ["recovery-plans"],
    queryFn: () => apiFetch<Plan[]>("/api/recovery/plans"),
  });
  const open = plans?.filter((p) => p.status === "DRAFT") ?? [];
  const done = plans?.filter((p) => p.status === "APPROVED") ?? [];
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Lessons to move</h1>
        <p className="max-w-2xl text-sm text-muted-foreground">
          When a car breaks down or an instructor is away, lessons that can keep their time are moved
          for you. The rest wait here. Learners can also pick a new time themselves.
        </p>
      </div>
      {isLoading && <Skeleton className="h-40 w-full rounded-3xl" />}
      {error && <p className="text-sm text-destructive">{error.message}</p>}
      {plans && open.length === 0 && (
        <p className="flex items-center gap-2 rounded-3xl border bg-card p-5 text-sm">
          <Check className="size-4 text-brand-olive" /> Nothing to move.
        </p>
      )}
      {open.map((p) => (
        <PlanCard key={p.id} plan={p} />
      ))}
      {done.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-lg font-semibold">Sorted out</h2>
          <ul className="divide-y rounded-3xl border bg-card text-sm">
            {done.slice(0, 10).map((p) => (
              <li key={p.id} className="flex flex-wrap justify-between gap-2 px-5 py-3">
                <span>
                  {p.about} {WHY[p.reason] ?? "was not available"}
                </span>
                <span className="text-muted-foreground">{when(p.created_at)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

export default function RecoveryPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF"]}>
      <LessonsToMove />
    </RequireRole>
  );
}
