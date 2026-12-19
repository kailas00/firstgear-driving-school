"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarClock, Phone } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { Button } from "@/components/ui/button";

interface Suggestion {
  start: string;
  end: string;
  instructor_name: string;
  vehicle_name: string;
}

interface StrandedLesson {
  id: string;
  learner_name: string;
  learner_phone: string | null;
  start: string;
  end: string;
  vehicle_name: string;
  suggestions: Suggestion[];
}

function when(iso: string) {
  return new Date(iso).toLocaleString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
  });
}

/**
 * Lessons whose car broke down and that the system couldn't move by itself.
 * Learners pick a new time; staff see everyone left and can pick for them.
 * Shows nothing when there is nothing to do.
 */
export function NeedsNewTimeCard({ staffView }: { staffView: boolean }) {
  const t = useT();
  const qc = useQueryClient();
  const query = useQuery<StrandedLesson[], ApiError>({
    queryKey: ["needs-new-time"],
    queryFn: () => apiFetch<StrandedLesson[]>("/api/lessons/needs-new-time"),
    refetchInterval: 60_000,
  });
  const move = useMutation({
    mutationFn: ({ id, start }: { id: string; start: string }) =>
      apiFetch(`/api/lessons/${id}/move`, {
        method: "POST",
        body: JSON.stringify({ start }),
      }),
    onSuccess: () => {
      toast.success(t("Lesson moved. We've sent the new time."));
      qc.invalidateQueries({ queryKey: ["needs-new-time"] });
      qc.invalidateQueries({ queryKey: ["lessons-month"] });
    },
    onError: (err: ApiError) => {
      toast.error(err.message);
      qc.invalidateQueries({ queryKey: ["needs-new-time"] });
    },
  });

  const rows = query.data ?? [];
  if (rows.length === 0) return null;

  return (
    <section className="rounded-3xl border border-amber-300 bg-amber-50 p-5">
      <div className="mb-3 flex items-center gap-2">
        <CalendarClock className="size-4 text-amber-700" />
        <h2 className="font-semibold">
          {staffView
            ? t("Needs a new time")
            : t("Your lesson needs a new time")}
        </h2>
        {staffView && (
          <span className="rounded-full bg-amber-200 px-2 text-xs tabular-nums">
            {rows.length}
          </span>
        )}
      </div>
      <p className="mb-4 text-sm text-muted-foreground">
        {staffView
          ? t(
              "A car broke down and no other car was free at these times. The learners have been asked to pick a new time; you can pick for them."
            )
          : t(
              "The car for this lesson broke down and no other car is free then. Pick a new time below. Your hours are safe."
            )}
      </p>
      <ul className="space-y-3">
        {rows.map((row) => (
          <li key={row.id} className="rounded-2xl bg-background p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-sm">
                {staffView && (
                  <span className="font-medium">{row.learner_name} · </span>
                )}
                <span className="text-muted-foreground line-through">
                  {when(row.start)}
                </span>
              </div>
              {staffView && row.learner_phone && (
                <a
                  href={`tel:${row.learner_phone}`}
                  className="inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm hover:bg-muted"
                >
                  <Phone className="size-3.5" />
                  {t("Call")}
                </a>
              )}
            </div>
            {row.suggestions.length === 0 ? (
              <p className="mt-2 text-sm text-muted-foreground">
                {t("No free time this week yet. We'll keep looking.")}
              </p>
            ) : (
              <div className="mt-3 flex flex-wrap gap-2">
                {row.suggestions.map((s) => (
                  <Button
                    key={s.start}
                    size="sm"
                    className="rounded-full"
                    disabled={move.isPending}
                    onClick={() => move.mutate({ id: row.id, start: s.start })}
                  >
                    {when(s.start)}
                  </Button>
                ))}
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
