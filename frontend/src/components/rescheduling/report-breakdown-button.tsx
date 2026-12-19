"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { TriangleAlert } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

const REASONS = [
  "Flat tyre",
  "Won't start",
  "Clutch or brakes",
  "Overheating",
  "Accident",
  "Something else",
] as const;

interface Outcome {
  affected_lessons: { result: "stopped" | "moved" | "needs_new_time" }[];
}

/**
 * The instructor reports a breakdown in one tap. The server takes the car off the road,
 * stops the lesson running now, moves later lessons to another free car and asks the
 * rest of the learners to pick a new time. This shows what happened.
 */
export function ReportBreakdownButton({
  vehicleId,
  vehicleName,
}: {
  vehicleId: string;
  vehicleName: string;
}) {
  const t = useT();
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState<string>("");
  const [outcome, setOutcome] = useState<Outcome | null>(null);

  const report = useMutation({
    mutationFn: () =>
      apiFetch<Outcome>("/api/fleet/breakdowns", {
        method: "POST",
        body: JSON.stringify({ vehicle: vehicleId, description: reason }),
      }),
    onSuccess: (data) => {
      setOutcome(data);
      qc.invalidateQueries();
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const count = (r: string) =>
    outcome?.affected_lessons.filter((l) => l.result === r).length ?? 0;

  function close() {
    setOpen(false);
    setReason("");
    setOutcome(null);
  }

  return (
    <>
      <Button
        size="sm"
        variant="outline"
        className="mt-3 rounded-full border-red-300 text-red-700 hover:bg-red-50"
        onClick={() => setOpen(true)}
      >
        <TriangleAlert className="size-3.5" />
        {t("Car broke down")}
      </Button>
      <Dialog open={open} onOpenChange={(o) => (o ? setOpen(true) : close())}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>
              {outcome ? t("Done. Here's what happened") : `${t("What happened to")} ${vehicleName}?`}
            </DialogTitle>
          </DialogHeader>
          {outcome ? (
            <ul className="space-y-2 text-sm">
              <li>{t("The car is off the road until a mechanic marks it fixed.")}</li>
              {count("stopped") > 0 && (
                <li>{t("Today's lesson was stopped and the learner got their hours back.")}</li>
              )}
              <li>
                <b className="tabular-nums">{count("moved")}</b>{" "}
                {t("lessons moved to another car at the same time. Learners were told.")}
              </li>
              <li>
                <b className="tabular-nums">{count("needs_new_time")}</b>{" "}
                {t("learners were asked to pick a new time. Staff can see them.")}
              </li>
            </ul>
          ) : (
            <div className="grid grid-cols-2 gap-2">
              {REASONS.map((r) => (
                <button
                  key={r}
                  type="button"
                  onClick={() => setReason(r)}
                  className={`rounded-2xl border px-3 py-3 text-left text-sm transition ${
                    reason === r ? "border-foreground bg-foreground text-background" : "hover:bg-muted"
                  }`}
                >
                  {t(r)}
                </button>
              ))}
            </div>
          )}
          <DialogFooter>
            {outcome ? (
              <Button className="rounded-full" onClick={close}>
                {t("Close")}
              </Button>
            ) : (
              <Button
                className="rounded-full bg-red-600 hover:bg-red-700"
                disabled={!reason || report.isPending}
                onClick={() => report.mutate()}
              >
                {report.isPending ? t("Reporting…") : t("Report breakdown")}
              </Button>
            )}
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
