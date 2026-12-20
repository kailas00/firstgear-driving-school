"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Car,
  ClipboardCheck,
  Clock,
  ExternalLink,
  MapPin,
  Navigation,
  Phone,
  Play,
} from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { StatusBadge } from "@/components/status-badge";
import {
  InstructorRouteMap,
  type DepotPoint,
  type InstructorMapStop,
} from "@/components/tracking/instructor-route-map";
import { ReportBreakdownButton } from "@/components/rescheduling/report-breakdown-button";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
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

interface AssignedVehicle {
  id: string;
  name: string;
  registration_number: string;
  vehicle_type: string;
  make_model: string;
  status: string;
  is_dual_control: boolean;
  odometer_km: number;
}

interface LessonItem {
  id: string;
  learner_name: string;
  learner_phone: string | null;
  vehicle_name: string;
  vehicle_registration: string;
  vehicle_model: string;
  start: string;
  end: string;
  kind: string;
  status: string;
  started_at: string | null;
  pickup_started_at: string | null;
  pickup_required: boolean;
  pickup_address: string;
  pickup_lat: number | null;
  pickup_lng: number | null;
  pickup_mode: string;
  pickup_stop_name: string;
  has_report: boolean;
}

interface InstructorOverview {
  today: string;
  instructor: {
    name: string;
    username: string;
    shift: string;
    shift_hours: string;
    teaches_car: boolean;
    teaches_scooter: boolean;
  };
  assigned_vehicles: AssignedVehicle[];
  depot: DepotPoint;
  summary: {
    today_total: number;
    today_completed: number;
    today_pending: number;
    today_pickups: number;
    upcoming_total: number;
    trials_total: number;
  };
  today_lessons: LessonItem[];
  upcoming_lessons: LessonItem[];
  trials: LessonItem[];
  map_source: "today" | "upcoming" | "none";
  map_stops: InstructorMapStop[];
}

function formatTimeRange(startIso: string, endIso: string) {
  const opts: Intl.DateTimeFormatOptions = { hour: "2-digit", minute: "2-digit" };
  return `${new Date(startIso).toLocaleTimeString("en-IN", opts)} – ${new Date(
    endIso
  ).toLocaleTimeString("en-IN", opts)}`;
}

function formatDay(iso: string) {
  return new Date(iso).toLocaleDateString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
  });
}

export function InstructorHome({ mode = "dashboard" }: { mode?: "dashboard" | "today" }) {
  const qc = useQueryClient();
  const [selectedStopId, setSelectedStopId] = useState<string | null>(null);
  const [activeLesson, setActiveLesson] = useState<LessonItem | null>(null);
  const [pinTarget, setPinTarget] = useState<LessonItem | null>(null);
  const [pinCode, setPinCode] = useState("");
  const [notes, setNotes] = useState("");
  const [scores, setScores] = useState<Record<string, number>>(() =>
    Object.fromEntries(SKILLS.map((s) => [s, 3]))
  );

  const overviewQuery = useQuery<InstructorOverview, ApiError>({
    queryKey: ["instructor-overview"],
    queryFn: () => apiFetch<InstructorOverview>("/api/lessons/instructor/overview"),
  });

  const startMutation = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/lessons/${id}/start`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["instructor-overview"] });
      setPinTarget(null);
      setPinCode("");
      toast.success("Lesson started.");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const startPinMutation = useMutation({
    mutationFn: ({ id, pin }: { id: string; pin: string }) =>
      apiFetch(`/api/lessons/${id}/start-pin`, {
        method: "POST",
        body: JSON.stringify({ pin }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["instructor-overview"] });
      setPinTarget(null);
      setPinCode("");
      toast.success("Attendance PIN verified. Lesson started.");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const noShowMutation = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/lessons/${id}/no-show`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["instructor-overview"] });
      toast.success("Marked as no-show.");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const onMyWayMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch<{ detail: string }>(`/api/tracking/lessons/${id}/on-my-way`, {
        method: "POST",
      }),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["instructor-overview"] });
      toast.success(res.detail || "Learner notified.");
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
      qc.invalidateQueries({ queryKey: ["instructor-overview"] });
      toast.success("Report saved.");
      setActiveLesson(null);
      setNotes("");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  if (overviewQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64 rounded-2xl" />
        <Skeleton className="h-28 w-full rounded-3xl" />
        <Skeleton className="h-80 w-full rounded-3xl" />
      </div>
    );
  }

  if (overviewQuery.isError || !overviewQuery.data) {
    return (
      <Card className="rounded-3xl">
        <CardContent className="py-10 text-center text-sm text-muted-foreground">
          {overviewQuery.error?.message || "Could not load your schedule right now."}
        </CardContent>
      </Card>
    );
  }

  const data = overviewQuery.data;
  const primaryVehicle = data.assigned_vehicles[0] ?? null;
  const showsToday = data.today_lessons.length > 0;
  const mapSourceLabel =
    data.map_source === "today"
      ? `${data.map_stops.length} pickup stop(s) for today`
      : data.map_source === "upcoming"
      ? `No pickups left today — showing ${data.map_stops.length} upcoming stop(s)`
      : "No pickup coordinates assigned yet (showing school depot)";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h1 className="text-3xl font-semibold tracking-tight">
            {mode === "today" ? "Today's schedule" : `Welcome, ${data.instructor.name}`}
          </h1>
          <p className="text-sm text-muted-foreground">
            {data.instructor.shift.charAt(0) + data.instructor.shift.slice(1).toLowerCase()} shift (
            {data.instructor.shift_hours}) ·{" "}
            {[
              data.instructor.teaches_car ? "Car" : null,
              data.instructor.teaches_scooter ? "Scooter" : null,
            ]
              .filter(Boolean)
              .join(" & ")}
          </p>
        </div>
        <Link
          href="/tracking"
          className="inline-flex h-10 items-center gap-2 rounded-full border border-input bg-card px-4 text-sm font-medium hover:bg-muted"
        >
          <Navigation className="size-4 text-brand-olive" />
          Share live GPS
        </Link>
      </div>

      {/* Top job strip: Assigned car FIRST, then today's job counts */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Card className="rounded-3xl bg-accent/45 sm:col-span-2">
          <CardContent className="pt-6">
            <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-brand-olive">
              <Car className="size-3.5" />
              Your assigned car
            </p>
            {primaryVehicle ? (
              <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xl font-semibold">{primaryVehicle.name}</p>
                  <p className="text-xs text-foreground/80">
                    {primaryVehicle.registration_number} · {primaryVehicle.make_model}
                  </p>
                  <p className="mt-1 text-xs text-foreground/70">
                    {primaryVehicle.is_dual_control ? "Dual control" : primaryVehicle.vehicle_type} ·{" "}
                    {primaryVehicle.odometer_km.toLocaleString("en-IN")} km
                  </p>
                </div>
                {primaryVehicle.status === "BROKEN_DOWN" ? (
                  <p className="text-xs font-medium text-red-700">
                    Off the road. Lessons are being moved to another car.
                  </p>
                ) : (
                  <ReportBreakdownButton
                    vehicleId={primaryVehicle.id}
                    vehicleName={primaryVehicle.name}
                  />
                )}
              </div>
            ) : (
              <p className="mt-2 text-sm text-foreground/80">No vehicle assigned yet</p>
            )}
          </CardContent>
        </Card>

        <Card className="rounded-3xl">
          <CardContent className="pt-6">
            <p className="text-xs text-muted-foreground">Today&apos;s jobs</p>
            <p className="mt-1 text-3xl font-semibold tabular-nums">
              {data.summary.today_completed}/{data.summary.today_total}
            </p>
            <p className="text-xs text-muted-foreground">
              {data.summary.today_pending} left to finish
            </p>
          </CardContent>
        </Card>

        <Card className="rounded-3xl">
          <CardContent className="pt-6">
            <p className="text-xs text-muted-foreground">Pickups assigned</p>
            <p className="mt-1 text-3xl font-semibold tabular-nums">
              {data.summary.today_pickups}
            </p>
            <p className="text-xs text-muted-foreground">
              {data.summary.upcoming_total} jobs next 7 days
            </p>
          </CardContent>
        </Card>

        <Card className="rounded-3xl">
          <CardContent className="pt-6">
            <p className="text-xs text-muted-foreground">Assigned trials</p>
            <p className="mt-1 text-3xl font-semibold tabular-nums">
              {data.summary.trials_total}
            </p>
            <Link href="/crm/my-trials" className="text-xs text-brand-olive hover:underline">
              Open trial list
            </Link>
          </CardContent>
        </Card>
      </div>

      {/* Today's assigned work */}
      <section className="space-y-3">
        <h2 className="text-xl font-semibold tracking-tight">
          {showsToday ? "Assigned work today" : "Assigned work today (none scheduled)"}
        </h2>
        {!showsToday ? (
          <Card className="rounded-3xl">
            <CardContent className="py-8 text-sm text-muted-foreground">
              No lessons are booked for today. Check your upcoming assigned lessons below.
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {data.today_lessons.map((lesson, idx) => {
              const hasCoords = lesson.pickup_lat !== null && lesson.pickup_lng !== null;
              const isSelected = selectedStopId === lesson.id;
              return (
                <Card
                  key={lesson.id}
                  onClick={() => hasCoords && setSelectedStopId(lesson.id)}
                  className={`rounded-3xl transition-colors ${
                    isSelected ? "border-foreground" : ""
                  }`}
                >
                  <CardContent className="flex flex-col gap-4 pt-6 lg:flex-row lg:items-center lg:justify-between">
                    <div className="space-y-1.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="inline-flex size-6 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                          {idx + 1}
                        </span>
                        <span className="text-lg font-semibold">{lesson.learner_name}</span>
                        <Badge variant="outline" className="rounded-full">
                          {lesson.kind}
                        </Badge>
                        <StatusBadge status={lesson.status} />
                      </div>
                      <p className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground tabular-nums">
                        <span className="inline-flex items-center gap-1">
                          <Clock className="size-3.5" />
                          {formatTimeRange(lesson.start, lesson.end)}
                        </span>
                        <span className="inline-flex items-center gap-1">
                          <Car className="size-3.5" />
                          {lesson.vehicle_name} ({lesson.vehicle_registration})
                        </span>
                        {lesson.learner_phone && (
                          <span className="inline-flex items-center gap-1">
                            <Phone className="size-3.5" />
                            {lesson.learner_phone}
                          </span>
                        )}
                      </p>
                      <p className="flex items-center gap-1.5 text-sm text-foreground">
                        <MapPin className="size-3.5 shrink-0 text-brand-olive" />
                        <span>
                          {lesson.pickup_stop_name
                            ? `Stop: ${lesson.pickup_stop_name}`
                            : lesson.pickup_address || "At school depot"}
                        </span>
                      </p>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      {hasCoords && (
                        <a
                          href={`https://www.google.com/maps/dir/?api=1&destination=${lesson.pickup_lat},${lesson.pickup_lng}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex h-9 items-center gap-1.5 rounded-full border border-input px-3.5 text-xs font-medium hover:bg-muted"
                        >
                          <ExternalLink className="size-3.5" />
                          Navigate
                        </a>
                      )}
                      {lesson.status === "SCHEDULED" && !lesson.pickup_started_at && (
                        <Button
                          size="sm"
                          variant="outline"
                          className="rounded-full"
                          disabled={onMyWayMutation.isPending}
                          onClick={() => onMyWayMutation.mutate(lesson.id)}
                        >
                          <Navigation className="size-3.5" />
                          On my way
                        </Button>
                      )}
                      {lesson.status === "SCHEDULED" && !lesson.started_at && (
                        <>
                          <Button
                            size="sm"
                            variant="outline"
                            className="rounded-full"
                            onClick={() => {
                              setPinTarget(lesson);
                              setPinCode("");
                            }}
                          >
                            <Play className="size-3.5" />
                            Start
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            className="rounded-full text-destructive"
                            disabled={noShowMutation.isPending}
                            onClick={() => {
                              if (window.confirm(`Mark ${lesson.learner_name} as no-show?`)) {
                                noShowMutation.mutate(lesson.id);
                              }
                            }}
                          >
                            No-show
                          </Button>
                        </>
                      )}
                      {!lesson.has_report && lesson.status !== "CANCELLED" && (
                        <Button
                          size="sm"
                          className="rounded-full"
                          onClick={() => setActiveLesson(lesson)}
                        >
                          <ClipboardCheck className="size-3.5" />
                          Save report
                        </Button>
                      )}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
      </section>

      {/* Interactive pickup route map */}
      <InstructorRouteMap
        depot={data.depot}
        stops={data.map_stops}
        sourceLabel={mapSourceLabel}
        activeLessonId={selectedStopId}
        onSelectStop={setSelectedStopId}
      />

      {/* Upcoming lessons (next 7 days) */}
      {data.upcoming_lessons.length > 0 && (
        <Card className="rounded-3xl">
          <CardHeader>
            <CardTitle className="text-base">Upcoming work (next 7 days)</CardTitle>
          </CardHeader>
          <CardContent className="divide-y p-0">
            {data.upcoming_lessons.slice(0, 8).map((lesson) => (
              <div
                key={lesson.id}
                className="flex flex-wrap items-center justify-between gap-3 px-6 py-4 text-sm"
              >
                <div className="space-y-0.5">
                  <p className="font-medium">
                    {formatDay(lesson.start)} · {formatTimeRange(lesson.start, lesson.end)} —{" "}
                    {lesson.learner_name}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {lesson.vehicle_name} ({lesson.vehicle_registration}) ·{" "}
                    {lesson.pickup_stop_name || lesson.pickup_address || "School depot"}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="outline" className="rounded-full">
                    {lesson.kind}
                  </Badge>
                  {lesson.pickup_lat !== null && lesson.pickup_lng !== null && (
                    <a
                      href={`https://www.google.com/maps/dir/?api=1&destination=${lesson.pickup_lat},${lesson.pickup_lng}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs font-medium text-brand-olive hover:underline"
                    >
                      Map
                    </a>
                  )}
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Start / attendance PIN dialog */}
      <Dialog
        open={Boolean(pinTarget)}
        onOpenChange={(open) => {
          if (!open) {
            setPinTarget(null);
            setPinCode("");
          }
        }}
      >
        <DialogContent className="rounded-3xl sm:max-w-sm">
          <DialogHeader>
            <DialogTitle>Start lesson — {pinTarget?.learner_name}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3">
            <p className="text-xs text-muted-foreground">
              Ask the learner for their 4-digit attendance PIN, or start directly if offline.
            </p>
            <div className="space-y-1.5">
              <Label htmlFor="att-pin">4-digit PIN</Label>
              <Input
                id="att-pin"
                inputMode="numeric"
                maxLength={4}
                value={pinCode}
                onChange={(e) => setPinCode(e.target.value.replace(/\D/g, ""))}
                placeholder="1234"
                className="text-center text-xl tracking-[0.4em]"
              />
            </div>
          </div>
          <DialogFooter className="flex-col gap-2 sm:flex-row">
            <Button
              variant="outline"
              className="rounded-full"
              disabled={startMutation.isPending}
              onClick={() => pinTarget && startMutation.mutate(pinTarget.id)}
            >
              Start without PIN
            </Button>
            <Button
              className="rounded-full"
              disabled={pinCode.length !== 4 || startPinMutation.isPending}
              onClick={() =>
                pinTarget && startPinMutation.mutate({ id: pinTarget.id, pin: pinCode })
              }
            >
              Verify &amp; start
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Skill report dialog */}
      <Dialog
        open={Boolean(activeLesson)}
        onOpenChange={(open) => {
          if (!open) setActiveLesson(null);
        }}
      >
        <DialogContent className="max-h-[90vh] overflow-y-auto rounded-3xl sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>Skill report — {activeLesson?.learner_name}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3">
            {SKILLS.map((skill) => (
              <div key={skill} className="flex items-center justify-between gap-2 text-sm">
                <Label>{skill.replace(/_/g, " ")}</Label>
                <div className="flex gap-1">
                  {[1, 2, 3, 4, 5].map((n) => (
                    <button
                      key={n}
                      type="button"
                      onClick={() => setScores((prev) => ({ ...prev, [skill]: n }))}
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
            <Button variant="outline" className="rounded-full" onClick={() => setActiveLesson(null)}>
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
