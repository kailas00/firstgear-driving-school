"use client";

import { useEffect, useState } from "react";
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
import { codeLabel, lessonKind } from "@/lib/labels";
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

type Step = "way" | "start" | "report" | null;

/** The one thing to do next for a lesson. */
function nextStep(l: LessonItem, now: number): Step {
  if (l.has_report || !["SCHEDULED", "ATTENDED"].includes(l.status)) return null;
  if (l.started_at || new Date(l.end).getTime() < now) return "report";
  const soon = new Date(l.start).getTime() - now < 30 * 60_000;
  return l.pickup_lat !== null && soon && !l.pickup_started_at ? "way" : "start";
}

export function InstructorHome() {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 60_000);
    return () => clearInterval(timer);
  }, []);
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
      toast.success("Lesson started.");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const noShowMutation = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/lessons/${id}/no-show`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["instructor-overview"] });
      toast.success("Marked as missed.");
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
      ? `Pickups today: ${data.map_stops.length}`
      : data.map_source === "upcoming"
      ? `No pickups left today. Showing the next ${data.map_stops.length}`
      : "No pickups yet. The map shows the school.";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border bg-card p-5">
        <div className="text-sm">
          <p className="flex items-center gap-2 font-semibold">
            <Car className="size-4 text-brand-olive" />
            {primaryVehicle
              ? `${primaryVehicle.name}, ${primaryVehicle.make_model}, ${primaryVehicle.registration_number}`
              : "No usual car. Each lesson shows which one to take."}
          </p>
          <p className="mt-0.5 text-muted-foreground">Your shift: {data.instructor.shift_hours}</p>
          {primaryVehicle?.status === "BROKEN_DOWN" && (
            <p className="mt-1 font-medium text-destructive">
              Off the road. Lessons are being moved to another car.
            </p>
          )}
        </div>
        {primaryVehicle && primaryVehicle.status !== "BROKEN_DOWN" && (
          <ReportBreakdownButton vehicleId={primaryVehicle.id} vehicleName={primaryVehicle.name} />
        )}
      </div>

      {/* Today's assigned work */}
      <section className="space-y-3">
        <h2 className="text-xl font-semibold tracking-tight">
          Lessons today
          {showsToday && (
            <span className="ml-2 text-sm font-normal text-muted-foreground">
              {data.summary.today_completed} of {data.summary.today_total} done
            </span>
          )}
        </h2>
        {!showsToday ? (
          <Card className="rounded-3xl">
            <CardContent className="py-8 text-sm text-muted-foreground">
              No lessons today.
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {data.today_lessons.map((lesson, idx) => {
              const hasCoords = lesson.pickup_lat !== null && lesson.pickup_lng !== null;
              const isSelected = selectedStopId === lesson.id;
              const step = nextStep(lesson, now);
              return (
                <Card
                  key={lesson.id}
                  onClick={() => hasCoords && setSelectedStopId(lesson.id)}
                  className={`rounded-3xl transition-colors ${
                    isSelected ? "border-foreground" : ""
                  }`}
                >
                  <CardContent className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                    <div className="space-y-1.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="inline-flex size-6 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                          {idx + 1}
                        </span>
                        <span className="text-lg font-semibold">{lesson.learner_name}</span>
                        <Badge variant="outline" className="rounded-full">
                          {lessonKind(lesson.kind)}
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
                            ? lesson.pickup_stop_name
                            : lesson.pickup_address || "Meets at the school"}
                        </span>
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 lg:justify-end">
                      {(step === "start" || step === "way") && new Date(lesson.start).getTime() <= now && (
                        <Button
                          size="sm"
                          variant="ghost"
                          className="rounded-full text-muted-foreground"
                          disabled={noShowMutation.isPending}
                          onClick={() => {
                            if (window.confirm(`${lesson.learner_name} didn't come? The lesson hour will be used up.`)) {
                              noShowMutation.mutate(lesson.id);
                            }
                          }}
                        >
                          Didn&apos;t come
                        </Button>
                      )}
                      {hasCoords && step !== null && step !== "report" && (
                        <a
                          href={`https://www.google.com/maps/dir/?api=1&destination=${lesson.pickup_lat},${lesson.pickup_lng}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex h-9 items-center gap-1.5 rounded-full border border-input px-3.5 text-sm font-medium hover:bg-muted"
                        >
                          <ExternalLink className="size-3.5" />
                          Directions
                        </a>
                      )}
                      {step === "way" && (
                        <>
                          <Button size="sm" variant="outline" className="h-9 rounded-full" onClick={() => setPinTarget(lesson)}>
                            Start lesson
                          </Button>
                          <Button
                            className="h-9 rounded-full"
                            disabled={onMyWayMutation.isPending}
                            onClick={() => onMyWayMutation.mutate(lesson.id)}
                          >
                            <Navigation className="size-3.5" />
                            I&apos;m on my way
                          </Button>
                        </>
                      )}
                      {step === "start" && (
                        <Button className="h-9 rounded-full" onClick={() => setPinTarget(lesson)}>
                          <Play className="size-3.5" />
                          Start lesson
                        </Button>
                      )}
                      {step === "report" && (
                        <Button className="h-9 rounded-full" onClick={() => setActiveLesson(lesson)}>
                          <ClipboardCheck className="size-3.5" />
                          Finish and save report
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
            <CardTitle className="text-base">Next 7 days</CardTitle>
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
                    {lesson.pickup_stop_name || lesson.pickup_address || "Meets at the school"}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="outline" className="rounded-full">
                    {lessonKind(lesson.kind)}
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
            <DialogTitle>Start lesson with {pinTarget?.learner_name}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3">
            <p className="text-xs text-muted-foreground">
              Ask the learner for the 4-digit PIN on their home screen.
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
              Start lesson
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
            <DialogTitle>How did {activeLesson?.learner_name} do?</DialogTitle>
          </DialogHeader>
          <div className="space-y-3">
            <p className="text-xs text-muted-foreground">1 means needs a lot of help, 5 means does it alone.</p>
            {SKILLS.map((skill) => (
              <div key={skill} className="flex items-center justify-between gap-2 text-sm">
                <Label>{codeLabel(skill)}</Label>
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
