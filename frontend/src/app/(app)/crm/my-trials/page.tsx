"use client";

import { useState } from "react";
import { toast } from "sonner";
import { RequireRole } from "@/lib/auth";
import { useMarkTrialDone, useMyTrials } from "@/lib/crm";
import type { MyTrial, TrialVerdict } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";

const VERDICTS: readonly { value: TrialVerdict; label: string }[] = [
  { value: "READY_TO_ENROL", label: "Ready to enrol" },
  { value: "NEEDS_MORE_TIME", label: "Needs more time" },
  { value: "NOT_INTERESTED", label: "Not interested" },
];

const VERDICT_LABELS = Object.fromEntries(
  VERDICTS.map((v) => [v.value, v.label])
);

function formatSlot(startIso: string, endIso: string): string {
  const s = new Date(startIso);
  const e = new Date(endIso);
  if (Number.isNaN(s.getTime())) return startIso;
  const datePart = new Intl.DateTimeFormat("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
  }).format(s);
  const timeFmt = new Intl.DateTimeFormat("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
  });
  return `${datePart} · ${timeFmt.format(s)}–${timeFmt.format(e)}`;
}

function MyTrialsContent() {
  const trialsQuery = useMyTrials();
  const markDone = useMarkTrialDone();

  const [activeTrial, setActiveTrial] = useState<MyTrial | null>(null);
  const [verdict, setVerdict] = useState<TrialVerdict>("READY_TO_ENROL");
  const [note, setNote] = useState("");

  function handleSave() {
    if (!activeTrial) return;
    markDone.mutate(
      { lessonId: activeTrial.lesson_id, verdict, note: note.trim() },
      {
        onSuccess: () => {
          toast.success("Trial verdict saved");
          setActiveTrial(null);
          setNote("");
        },
        onError: (err) => toast.error(err.message),
      }
    );
  }

  const trials = trialsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand-olive">
          Instructor schedule
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">My trials</h1>
        <p className="text-sm text-muted-foreground">
          Learner phone numbers appear only on the day of the trial lesson.
        </p>
      </div>

      {trialsQuery.isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-24 w-full rounded-3xl" />
          <Skeleton className="h-24 w-full rounded-3xl" />
        </div>
      ) : trialsQuery.isError ? (
        <p className="rounded-3xl border border-destructive/30 bg-card p-6 text-sm text-destructive">
          {trialsQuery.error?.message ?? "Could not load trials."}
        </p>
      ) : trials.length === 0 ? (
        <p className="rounded-3xl border bg-card p-8 text-center text-sm text-muted-foreground">
          No trial lessons assigned yet.
        </p>
      ) : (
        <div className="space-y-3">
          {trials.map((trial) => (
            <Card key={trial.lesson_id} className="rounded-3xl">
              <CardContent className="flex flex-col gap-4 pt-6 sm:flex-row sm:items-center sm:justify-between">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-lg font-semibold">
                      {trial.learner_name}
                    </span>
                    <Badge
                      variant={
                        trial.status === "COMPLETED" ? "default" : "secondary"
                      }
                      className="rounded-full"
                    >
                      {trial.status}
                    </Badge>
                  </div>
                  <p className="text-sm font-medium text-brand-olive">
                    {formatSlot(trial.start, trial.end)}
                  </p>
                  <p className="text-sm text-muted-foreground">
                    Phone:{" "}
                    {trial.phone ? (
                      <span className="font-medium text-foreground tabular-nums">
                        {trial.phone}
                      </span>
                    ) : (
                      <span>Visible on the trial date</span>
                    )}
                  </p>
                  {trial.pickup_address && (
                    <p className="text-xs text-muted-foreground">
                      Pickup: {trial.pickup_address}
                    </p>
                  )}
                  {trial.notes && (
                    <p className="text-xs text-muted-foreground">{trial.notes}</p>
                  )}
                  {trial.tags.length > 0 && (
                    <div className="flex flex-wrap gap-1 pt-1">
                      {trial.tags.map((t) => (
                        <span
                          key={t}
                          className="rounded-full bg-muted px-2 py-0.5 text-[11px] text-muted-foreground"
                        >
                          {t.replace(/_/g, " ").toLowerCase()}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                {trial.status !== "COMPLETED" && (
                  <Button
                    className="shrink-0 rounded-full"
                    onClick={() => {
                      setActiveTrial(trial);
                      setVerdict("READY_TO_ENROL");
                      setNote("");
                    }}
                  >
                    Mark done
                  </Button>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <Dialog
        open={Boolean(activeTrial)}
        onOpenChange={(open) => {
          if (!open) setActiveTrial(null);
        }}
      >
        <DialogContent className="rounded-3xl sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Record trial verdict</DialogTitle>
            <DialogDescription>
              {activeTrial?.learner_name} — share how the trial went so staff
              can follow up.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="trial-verdict">Verdict</Label>
              <Select
                value={verdict}
                items={VERDICT_LABELS}
                onValueChange={(v) => {
                  if (v) setVerdict(v as TrialVerdict);
                }}
              >
                <SelectTrigger id="trial-verdict" className="w-full rounded-xl">
                  <SelectValue placeholder="Choose verdict" />
                </SelectTrigger>
                <SelectContent>
                  {VERDICTS.map((v) => (
                    <SelectItem key={v.value} value={v.value}>
                      {v.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="trial-note">Note</Label>
              <Input
                id="trial-note"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Comfortable with clutch; prefers morning slot."
                className="rounded-xl"
              />
            </div>
          </div>
          <DialogFooter>
            <Button
              variant="outline"
              className="rounded-full"
              onClick={() => setActiveTrial(null)}
            >
              Cancel
            </Button>
            <Button
              className="rounded-full"
              disabled={markDone.isPending}
              onClick={handleSave}
            >
              {markDone.isPending ? "Saving..." : "Save verdict"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default function MyTrialsPage() {
  return (
    <RequireRole roles={["INSTRUCTOR", "STAFF", "OWNER"]}>
      <MyTrialsContent />
    </RequireRole>
  );
}
