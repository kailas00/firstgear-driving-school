"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarPlus, XCircle } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import type { Learner, PaginatedResponse } from "@/lib/types";
import { StatusBadge } from "@/components/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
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
import { useT } from "@/lib/i18n";

interface LessonRow {
  id: string;
  learner: string | null;
  learner_name: string;
  learner_phone: string | null;
  instructor_name: string;
  vehicle_name: string;
  vehicle_type: string;
  start: string;
  end: string;
  kind: string;
  status: string;
  extra_fee_paise: number;
}

interface SlotOption {
  start: string;
  end: string;
  instructor_id: string;
  vehicle_id: string;
}

interface ProgressResponse {
  learner_id: string;
  lessons_used: number;
  lessons_total: number;
  skills: { skill: string; avg_score: number }[];
}

function isoDate(offsetDays = 0): string {
  return new Date(Date.now() + offsetDays * 86400000).toISOString().slice(0, 10);
}

function formatTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(d);
}

const VEHICLE_LABELS = { CAR: "Car (45m)", SCOOTER: "Scooter (30m)" };

function ScheduleContent() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const isStaff = me?.role === "OWNER" || me?.role === "STAFF";
  const isLearner = me?.role === "LEARNER";

  const [slotDate, setSlotDate] = useState(() => isoDate(1));
  const [vehicleType, setVehicleType] = useState<"CAR" | "SCOOTER">("CAR");
  const [learnerId, setLearnerId] = useState("");
  const [kind, setKind] = useState<"REGULAR" | "EXTRA">("REGULAR");
  const [picked, setPicked] = useState<SlotOption | null>(null);
  const t = useT();

  const lessonsQuery = useQuery<LessonRow[], ApiError>({
    queryKey: ["lessons-list"],
    queryFn: () =>
      apiFetch<LessonRow[]>(
        `/api/lessons?from=${isoDate(0)}&to=${isoDate(7)}`
      ),
  });

  const learnersQuery = useQuery<PaginatedResponse<Learner>, ApiError>({
    queryKey: ["learners"],
    queryFn: () => apiFetch<PaginatedResponse<Learner>>("/api/learners"),
    enabled: isStaff,
  });

  const slotsQuery = useQuery<SlotOption[], ApiError>({
    queryKey: ["lesson-slots", slotDate, vehicleType, learnerId],
    queryFn: () => {
      const sp = new URLSearchParams({
        date: slotDate,
        vehicle_type: vehicleType,
      });
      if (isStaff && learnerId) sp.set("learner_id", learnerId);
      return apiFetch<SlotOption[]>(`/api/lessons/slots?${sp.toString()}`);
    },
    enabled: isStaff || isLearner,
  });

  const progressQuery = useQuery<ProgressResponse, ApiError>({
    queryKey: ["learner-progress", isStaff ? learnerId : "me"],
    queryFn: () =>
      apiFetch<ProgressResponse>(
        isStaff ? `/api/learners/${learnerId}/progress` : "/api/learners/me/progress"
      ),
    enabled: Boolean(isLearner || (isStaff && learnerId)),
  });

  const bookMutation = useMutation({
    mutationFn: (slot: SlotOption) =>
      apiFetch<LessonRow>("/api/lessons", {
        method: "POST",
        body: JSON.stringify({
          learner_id: isStaff ? learnerId : null,
          start: slot.start,
          vehicle_type: vehicleType,
          instructor_id: slot.instructor_id,
          vehicle_id: slot.vehicle_id,
          kind,
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["lessons-list"] });
      qc.invalidateQueries({ queryKey: ["lesson-slots"] });
      qc.invalidateQueries({ queryKey: ["lessons-home"] });
      setPicked(null);
      toast.success(t("Lesson booked. You can see it in the list."));
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const cancelMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch<LessonRow>(`/api/lessons/${id}/cancel`, { method: "POST" }),
    onSuccess: (lesson) => {
      qc.invalidateQueries({ queryKey: ["lessons-list"] });
      qc.invalidateQueries({ queryKey: ["lesson-slots"] });
      toast.success(
        lesson.status === "LATE_CANCELLED"
          ? "Late cancelled (<3h): counts toward lesson total"
          : "Lesson cancelled and slot freed"
      );
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const lessons = lessonsQuery.data ?? [];
  const learners = learnersQuery.data?.results ?? [];
  const learnerLabels = Object.fromEntries(
    learners.map((l) => [l.id, l.full_name])
  );

  // Group lessons by instructor column
  const byInstructor = new Map<string, LessonRow[]>();
  for (const lesson of lessons) {
    const arr = byInstructor.get(lesson.instructor_name) ?? [];
    arr.push(lesson);
    byInstructor.set(lesson.instructor_name, arr);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">{t("Your lessons")}</h1>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          {lessonsQuery.isLoading ? (
            <Skeleton className="h-56 w-full rounded-3xl" />
          ) : lessons.length === 0 ? (
            <Card className="rounded-3xl">
              <CardContent className="py-10 text-center text-sm text-muted-foreground">
                No lessons scheduled in the next 7 days.
              </CardContent>
            </Card>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {Array.from(byInstructor.entries()).map(([instName, rows]) => (
                <Card key={instName} className="rounded-3xl">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-base">{instName}</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2.5">
                    {rows.map((lesson) => (
                      <div
                        key={lesson.id}
                        className="space-y-1.5 rounded-2xl border bg-background p-3 text-sm"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium">
                            {lesson.learner_name}
                          </span>
                          <StatusBadge status={lesson.status} />
                        </div>
                        <p className="text-xs text-muted-foreground tabular-nums">
                          {new Date(lesson.start).toLocaleDateString("en-IN", {
                            weekday: "short",
                            day: "numeric",
                            month: "short",
                          })}{" "}
                          · {formatTime(lesson.start)}–{formatTime(lesson.end)}
                        </p>
                        <div className="flex items-center justify-between gap-2">
                          <Badge variant="outline" className="rounded-full text-[11px]">
                            {lesson.vehicle_name} · {lesson.kind}
                          </Badge>
                          {lesson.status === "SCHEDULED" && (
                            <Button
                              size="sm"
                              variant="ghost"
                              className="h-7 rounded-full text-xs text-destructive"
                              disabled={cancelMutation.isPending}
                              onClick={() => cancelMutation.mutate(lesson.id)}
                            >
                              <XCircle className="size-3.5" />
                              <span>{t("Cancel")}</span>
                            </Button>
                          )}
                        </div>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              ))}
            </div>
          )}

          {progressQuery.data && (
            <Card className="rounded-3xl">
              <CardHeader>
                <CardTitle className="text-base">
                  {t("Skills")} ({progressQuery.data.lessons_used} / {progressQuery.data.lessons_total}{" "}
                  {t("lessons done")})
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {progressQuery.data.skills.length === 0 ? (
                  <p className="text-xs text-muted-foreground">
                    No skill ratings yet.
                  </p>
                ) : (
                  progressQuery.data.skills.map((s) => (
                    <div key={s.skill} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span>{s.skill.replace(/_/g, " ")}</span>
                        <span className="font-semibold tabular-nums">
                          {s.avg_score} / 5
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-muted">
                        <div
                          className="h-full rounded-full bg-brand-olive"
                          style={{ width: `${(s.avg_score / 5) * 100}%` }}
                        />
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          )}
        </div>

        {(isStaff || isLearner) && (
          <Card className="h-fit rounded-3xl">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <CalendarPlus className="size-4" />
                <span>{t("Book a lesson")}</span>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {isStaff && (
                <div className="space-y-1.5">
                  <Label>Learner</Label>
                  <Select
                    value={learnerId}
                    items={learnerLabels}
                    onValueChange={(v) => setLearnerId(v ?? "")}
                  >
                    <SelectTrigger className="w-full rounded-xl">
                      <SelectValue placeholder="Choose learner" />
                    </SelectTrigger>
                    <SelectContent>
                      {learners.map((l) => (
                        <SelectItem key={l.id} value={l.id}>
                          {l.full_name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              )}

              <div className="grid grid-cols-2 gap-2">
                <div className="space-y-1">
                  <Label className="text-xs">Date</Label>
                  <Input
                    type="date"
                    value={slotDate}
                    onChange={(e) => setSlotDate(e.target.value)}
                    className="rounded-xl"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Vehicle</Label>
                  <Select
                    value={vehicleType}
                    items={VEHICLE_LABELS}
                    onValueChange={(v) => {
                      if (v === "CAR" || v === "SCOOTER") setVehicleType(v);
                    }}
                  >
                    <SelectTrigger className="w-full rounded-xl">
                      <SelectValue placeholder="Type" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="CAR">Car (45m)</SelectItem>
                      <SelectItem value="SCOOTER">Scooter (30m)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="flex gap-2">
                {(["REGULAR", "EXTRA"] as const).map((k) => (
                  <Button
                    key={k}
                    type="button"
                    size="sm"
                    variant={kind === k ? "default" : "outline"}
                    className="rounded-full"
                    onClick={() => setKind(k)}
                  >
                    {k === "REGULAR" ? "Regular" : "Extra (₹450)"}
                  </Button>
                ))}
              </div>

              <div className="space-y-2 pt-1">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  {t("Pick a time")}
                </p>
                {isStaff && !learnerId && (
                  <p className="text-xs text-muted-foreground">{t("Choose a learner first.")}</p>
                )}
                {slotsQuery.isLoading ? (
                  <Skeleton className="h-24 w-full rounded-xl" />
                ) : (slotsQuery.data ?? []).length === 0 ? (
                  <p className="text-xs text-muted-foreground">
                    {t("No free times on this day. Try another date.")}
                  </p>
                ) : (
                  <div className="flex max-h-72 flex-wrap gap-2 overflow-y-auto">
                    {(slotsQuery.data ?? []).slice(0, 24).map((slot) => (
                      <button
                        key={`${slot.start}-${slot.instructor_id}`}
                        type="button"
                        disabled={(isStaff && !learnerId) || bookMutation.isPending}
                        onClick={() => setPicked(picked?.start === slot.start && picked.instructor_id === slot.instructor_id ? null : slot)}
                        aria-pressed={picked?.start === slot.start && picked.instructor_id === slot.instructor_id}
                        className={`rounded-full border px-3 py-1.5 text-xs font-medium tabular-nums transition-colors disabled:opacity-50 ${
                          picked?.start === slot.start && picked.instructor_id === slot.instructor_id
                            ? "border-primary bg-primary text-primary-foreground"
                            : "border-border bg-background hover:border-foreground/40"
                        }`}
                      >
                        {formatTime(slot.start)}
                      </button>
                    ))}
                  </div>
                )}
                {picked && (slotsQuery.data ?? []).some((s) => s.start === picked.start && s.instructor_id === picked.instructor_id) && (
                  <button
                    type="button"
                    disabled={bookMutation.isPending || (isStaff && !learnerId)}
                    onClick={() => bookMutation.mutate(picked)}
                    className="mt-2 inline-flex h-11 w-full items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-60"
                  >
                    {bookMutation.isPending
                      ? t("Booking...")
                      : `${t("Book this lesson")} · ${formatTime(picked.start)}`}
                  </button>
                )}
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}

export default function SchedulePage() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "LEARNER", "PARENT", "INSTRUCTOR"]}>
      <ScheduleContent />
    </RequireRole>
  );
}
