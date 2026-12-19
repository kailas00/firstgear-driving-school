"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ClipboardCheck, Play } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";

const SKILLS = [
  "STEERING",
  "CLUTCH_CONTROL",
  "GEAR_CHANGE",
  "BRAKING",
  "MIRRORS_SIGNALS",
  "LANE_DISCIPLINE",
  "REVERSE_PARKING",
  "PARALLEL_PARKING",
  "HILL_START",
  "ROUNDABOUTS",
  "TRAFFIC_RULES",
] as const;

interface TodayLesson {
  id: string;
  learner_name: string;
  learner_phone: string | null;
  vehicle_name: string;
  start: string;
  end: string;
  kind: string;
  status: string;
  started_at: string | null;
  has_report: boolean;
}

function TodayContent() {
  const qc = useQueryClient();
  const today = new Date().toISOString().slice(0, 10);

  const [activeLesson, setActiveLesson] = useState<TodayLesson | null>(null);
  const [notes, setNotes] = useState("");
  const [scores, setScores] = useState<Record<string, number>>(() =>
    Object.fromEntries(SKILLS.map((s) => [s, 3]))
  );

  const query = useQuery<TodayLesson[], ApiError>({
    queryKey: ["today-lessons", today],
    queryFn: () =>
      apiFetch<TodayLesson[]>(`/api/lessons?from=${today}&to=${today}`),
  });

  const startMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/api/lessons/${id}/start`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["today-lessons", today] });
      toast.success("Lesson started");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const reportMutation = useMutation({
    mutationFn: () => {
      if (!activeLesson) throw new Error("No lesson selected");
      return apiFetch(`/api/lessons/${activeLesson.id}/report`, {
        method: "POST",
        body: JSON.stringify({
          notes: notes.trim(),
          ratings: SKILLS.map((skill) => ({ skill, score: scores[skill] ?? 3 })),
        }),
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["today-lessons", today] });
      toast.success("Lesson report saved");
      setActiveLesson(null);
      setNotes("");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const lessons = query.data ?? [];

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand-olive">
          Instructor daily view
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">Today</h1>
        <p className="text-sm text-muted-foreground">
          Start each lesson and record the 1–5 skill report right after.
        </p>
      </div>

      {query.isLoading ? (
        <Skeleton className="h-32 w-full rounded-3xl" />
      ) : lessons.length === 0 ? (
        <Card className="rounded-3xl">
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            No lessons scheduled for today.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {lessons.map((lesson) => (
            <Card key={lesson.id} className="rounded-3xl">
              <CardContent className="flex flex-col gap-4 pt-6 sm:flex-row sm:items-center sm:justify-between">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-lg font-semibold">
                      {lesson.learner_name}
                    </span>
                    <StatusBadge status={lesson.status} />
                  </div>
                  <p className="text-sm text-brand-olive tabular-nums">
                    {new Date(lesson.start).toLocaleTimeString("en-IN", {
                      hour: "2-digit",
                      minute: "2-digit",
                    })}{" "}
                    –{" "}
                    {new Date(lesson.end).toLocaleTimeString("en-IN", {
                      hour: "2-digit",
                      minute: "2-digit",
                    })}{" "}
                    · {lesson.vehicle_name}
                  </p>
                  {lesson.learner_phone && (
                    <p className="text-xs text-muted-foreground tabular-nums">
                      Phone: {lesson.learner_phone}
                    </p>
                  )}
                </div>

                <div className="flex flex-wrap gap-2">
                  {lesson.status === "SCHEDULED" && !lesson.started_at && (
                    <Button
                      size="sm"
                      variant="outline"
                      className="rounded-full"
                      disabled={startMutation.isPending}
                      onClick={() => startMutation.mutate(lesson.id)}
                    >
                      <Play className="size-3.5" />
                      <span>Start</span>
                    </Button>
                  )}
                  {!lesson.has_report && lesson.status !== "CANCELLED" && (
                    <Button
                      size="sm"
                      className="rounded-full"
                      onClick={() => setActiveLesson(lesson)}
                    >
                      <ClipboardCheck className="size-3.5" />
                      <span>Save report</span>
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <Dialog
        open={Boolean(activeLesson)}
        onOpenChange={(open) => {
          if (!open) setActiveLesson(null);
        }}
      >
        <DialogContent className="max-h-[90vh] overflow-y-auto rounded-3xl sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>
              Skill report — {activeLesson?.learner_name}
            </DialogTitle>
          </DialogHeader>

          <div className="space-y-3">
            {SKILLS.map((skill) => (
              <div
                key={skill}
                className="flex items-center justify-between gap-2 text-sm"
              >
                <Label>{skill.replace(/_/g, " ")}</Label>
                <div className="flex gap-1">
                  {[1, 2, 3, 4, 5].map((n) => (
                    <button
                      key={n}
                      type="button"
                      onClick={() =>
                        setScores((prev) => ({ ...prev, [skill]: n }))
                      }
                      className={`size-8 rounded-full border text-xs font-semibold transition-colors ${
                        scores[skill] === n
                          ? "border-primary bg-primary text-primary-foreground"
                          : "border-border bg-background hover:bg-muted"
                      }`}
                    >
                      {n}
                    </button>
                  ))}
                </div>
              </div>
            ))}
            <div className="space-y-1.5 pt-2">
              <Label htmlFor="rep-notes">Notes</Label>
              <Input
                id="rep-notes"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Smooth clutch control on hill start."
                className="rounded-xl"
              />
            </div>
          </div>

          <DialogFooter>
            <Button
              variant="outline"
              className="rounded-full"
              onClick={() => setActiveLesson(null)}
            >
              Cancel
            </Button>
            <Button
              className="rounded-full"
              disabled={reportMutation.isPending}
              onClick={() => reportMutation.mutate()}
            >
              Save report
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default function TodayPage() {
  return (
    <RequireRole roles={["INSTRUCTOR"]}>
      <TodayContent />
    </RequireRole>
  );
}
