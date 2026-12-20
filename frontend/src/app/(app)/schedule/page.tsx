"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarPlus, Car, Clock, MapPin, User, XCircle } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { NeedsNewTimeCard } from "@/components/rescheduling/needs-new-time-card";
import { WaitlistButton } from "@/components/rescheduling/waitlist-button";
import { ChooseCourseCard } from "@/components/learner/choose-course-card";
import { StatusBadge } from "@/components/status-badge";
import {
  MonthCalendar,
  istTodayIso,
  monthBoundsIso,
} from "@/components/schedule/month-calendar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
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
import { cn } from "@/lib/utils";

interface LessonRow {
  id: string;
  learner: string | null;
  learner_name: string;
  instructor: string;
  instructor_name: string;
  vehicle_name: string;
  vehicle_registration?: string;
  vehicle_type: string;
  pickup_address?: string;
  pickup_stop_name?: string;
  start: string;
  end: string;
  kind: string;
  status: string;
}

interface SlotVehicleOption {
  id: string;
  name: string;
  make_model: string;
  registration_number: string;
  fuel_type: string;
  fuel_cost_per_hour_paise: number;
}

interface SlotOption {
  start: string;
  end: string;
  instructor_id: string;
  instructor_name?: string;
  vehicle_id: string;
  vehicle_name?: string;
  free_instructors?: number;
  free_vehicles?: number;
  available_vehicles?: SlotVehicleOption[];
}

interface LearnerOverviewRow {
  id: string;
  full_name: string;
  course_name: string;
  vehicle_type?: string;
  pickup_address?: string;
  prefers_female_instructor?: boolean;
}

interface ProgressResponse {
  lessons_used: number;
  lessons_total: number;
  has_course?: boolean;
  course_requested?: string;
  course_pending?: { course_name: string; invoice_id: string; due_now_paise: number } | null;
}

const DAY_FIRST_HOUR = 6;
const DAY_LAST_HOUR = 20;
const HOUR_PX = 64;
const LENGTHS = [1, 2, 3, 4];

const timeFmt = new Intl.DateTimeFormat("en-IN", {
  hour: "numeric",
  minute: "2-digit",
});
function fmtTime(iso: string) {
  return timeFmt.format(new Date(iso)).toLowerCase();
}
function fmtReadableDate(iso: string) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Intl.DateTimeFormat("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(new Date(y, m - 1, d));
}
function istDateOf(iso: string) {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date(iso));
}
function hoursOf(l: { start: string; end: string }) {
  return Math.max(
    1,
    Math.ceil(
      (new Date(l.end).getTime() - new Date(l.start).getTime()) / 3_600_000
    )
  );
}

function ScheduleContent() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const isStaff = me?.role === "OWNER" || me?.role === "STAFF";
  const isLearner = me?.role === "LEARNER";
  const isInstructor = me?.role === "INSTRUCTOR";
  const canBook = isStaff || isLearner;

  const todayIso = useMemo(() => istTodayIso(), []);
  const [initY, initM] = todayIso.split("-").map(Number);

  // Single unified calendar state drives both booking AND the day plan below.
  const [calYear, setCalYear] = useState(initY);
  const [calMonth, setCalMonth] = useState(initM - 1);
  const [selectedDate, setSelectedDate] = useState(todayIso);

  const [hours, setHours] = useState(1);
  const [learnerId, setLearnerId] = useState("");
  const [vehicleType, setVehicleType] = useState<"CAR" | "SCOOTER">("CAR");
  const [pickupRequired, setPickupRequired] = useState(false);
  const [pickupAddress, setPickupAddress] = useState("");
  const [picked, setPicked] = useState<SlotOption | null>(null);
  const [manualInstructorId, setManualInstructorId] = useState("");
  const [manualVehicleId, setManualVehicleId] = useState("");

  const instructorsQuery = useQuery<{ results: { id: string; user_id: string; full_name: string; gender: string; teaches_car: boolean; teaches_scooter: boolean }[] }, ApiError>({
    queryKey: ["instructors"],
    queryFn: () => apiFetch("/api/instructors"),
    enabled: isStaff,
  });
  const vehiclesQuery = useQuery<
    {
      id: string;
      name: string;
      make_model: string;
      registration_number: string;
      vehicle_type: string;
      fuel_type?: string;
      fuel_cost_per_hour_paise?: number;
      status: string;
    }[],
    ApiError
  >({
    queryKey: ["fleet-vehicles"],
    queryFn: () => apiFetch("/api/fleet/vehicles"),
    enabled: isStaff,
  });
  const [instructorFilter, setInstructorFilter] = useState("ALL");

  const monthRange = useMemo(
    () => monthBoundsIso(calYear, calMonth),
    [calYear, calMonth]
  );

  // Fetch all lessons in the visible calendar month (powers both calendar dots & Day Plan)
  const monthLessonsQuery = useQuery<LessonRow[], ApiError>({
    queryKey: ["lessons-month", monthRange.from, monthRange.to],
    queryFn: () =>
      apiFetch<LessonRow[]>(
        `/api/lessons?from=${monthRange.from}&to=${monthRange.to}`
      ),
  });

  const learnersQuery = useQuery<LearnerOverviewRow[], ApiError>({
    queryKey: ["learners", "overview"],
    queryFn: () => apiFetch("/api/learners/overview"),
    enabled: isStaff,
  });
  const learners = useMemo(
    () => (learnersQuery.data ?? []).filter((l) => l.course_name),
    [learnersQuery.data]
  );
  const selectedLearner = useMemo(
    () => learners.find((l) => l.id === learnerId) ?? null,
    [learners, learnerId]
  );
  const learnerReady = isLearner || (isStaff && Boolean(learnerId));

  const progressQuery = useQuery<ProgressResponse, ApiError>({
    queryKey: ["learner-progress", isStaff ? learnerId : "me"],
    queryFn: () =>
      apiFetch<ProgressResponse>(
        isStaff
          ? `/api/learners/${learnerId}/progress`
          : "/api/learners/me/progress"
      ),
    enabled: canBook && learnerReady,
  });

  const countsByDate = useMemo(() => {
    const map: Record<string, number> = {};
    for (const l of monthLessonsQuery.data ?? []) {
      if (l.status === "CANCELLED") continue;
      const d = istDateOf(l.start);
      map[d] = (map[d] ?? 0) + 1;
    }
    return map;
  }, [monthLessonsQuery.data]);

  const dayLessons = useMemo(
    () =>
      (monthLessonsQuery.data ?? [])
        .filter((l) => istDateOf(l.start) === selectedDate)
        .filter(
          (l) => instructorFilter === "ALL" || l.instructor === instructorFilter
        ),
    [monthLessonsQuery.data, selectedDate, instructorFilter]
  );

  const instructorOptions = useMemo(() => {
    const seen = new Map<string, string>();
    for (const l of monthLessonsQuery.data ?? []) {
      if (!seen.has(l.instructor)) seen.set(l.instructor, l.instructor_name);
    }
    return Array.from(seen.entries());
  }, [monthLessonsQuery.data]);

  const isPastDate = selectedDate < todayIso;

  const forLearnerScheduled = (monthLessonsQuery.data ?? []).filter(
    (l) => l.status === "SCHEDULED" && (!isStaff || l.learner === learnerId)
  );
  const bookedHours = forLearnerScheduled
    .filter((l) => l.kind !== "EXTRA")
    .reduce((s, l) => s + hoursOf(l), 0);
  const [justPaid, setJustPaid] = useState(false);
  const noCourse = isLearner && progressQuery.data?.has_course === false;
  const total = progressQuery.data?.lessons_total ?? 0;
  const done = progressQuery.data?.lessons_used ?? 0;
  const left = Math.max(0, total - done - bookedHours);
  const kind = left > 0 ? "REGULAR" : "EXTRA";

  const slotsQuery = useQuery<SlotOption[], ApiError>({
    queryKey: ["lesson-slots", selectedDate, hours, vehicleType, learnerId],
    queryFn: () => {
      const sp = new URLSearchParams({
        date: selectedDate,
        vehicle_type: vehicleType,
        hours: String(hours),
      });
      if (isStaff && learnerId) sp.set("learner_id", learnerId);
      return apiFetch<SlotOption[]>(`/api/lessons/slots?${sp.toString()}`);
    },
    enabled: canBook && learnerReady && !isPastDate,
  });

  const bookMutation = useMutation({
    mutationFn: (slot: SlotOption) =>
      apiFetch<LessonRow>("/api/lessons", {
        method: "POST",
        body: JSON.stringify({
          learner_id: isStaff ? learnerId : null,
          start: slot.start,
          vehicle_type: vehicleType,
          instructor_id: (isStaff && manualInstructorId) || slot.instructor_id,
          vehicle_id: manualVehicleId || slot.vehicle_id,
          kind,
          hours,
          pickup_required: pickupRequired,
          pickup_address: pickupAddress.trim(),
        }),
      }),
    onSuccess: (lesson) => {
      for (const key of [
        "lessons-month",
        "lesson-slots",
        "learner-progress",
        "instructor-overview",
        "learners",
      ]) {
        qc.invalidateQueries({ queryKey: [key] });
      }
      setPicked(null);
      toast.success(`Booked: ${fmtTime(lesson.start)} – ${fmtTime(lesson.end)}`);
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const cancelMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch<LessonRow>(`/api/lessons/${id}/cancel`, { method: "POST" }),
    onSuccess: (lesson) => {
      for (const key of [
        "lessons-month",
        "lesson-slots",
        "learner-progress",
        "instructor-overview",
      ]) {
        qc.invalidateQueries({ queryKey: [key] });
      }
      toast.success(
        lesson.status === "LATE_CANCELLED"
          ? "Cancelled. Less than 3 hours' notice, so the hours still count."
          : "Cancelled. The hours are back."
      );
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const noShowMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch<LessonRow>(`/api/lessons/${id}/no-show`, { method: "POST" }),
    onSuccess: () => {
      for (const key of [
        "lessons-month",
        "lesson-slots",
        "learner-progress",
        "instructor-overview",
      ]) {
        qc.invalidateQueries({ queryKey: [key] });
      }
      toast.success("Marked as no-show. Lesson hour used.");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const slots = slotsQuery.data ?? [];

  return (
    <div className="space-y-8">
      {(isStaff || isLearner) && <NeedsNewTimeCard staffView={isStaff} />}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h1 className="text-3xl font-semibold tracking-tight">
            {isStaff ? "Schedule" : isInstructor ? "My schedule" : "Your lessons"}
          </h1>
          <p className="text-sm text-muted-foreground">
            {isStaff
              ? "Pick any date on the calendar to inspect the day plan or book a session."
              : isInstructor
              ? "Pick any date on the calendar to view your assigned lessons and pickup locations."
              : "Pick any date on the calendar to book a lesson or review your upcoming sessions."}
          </p>
        </div>
        {isInstructor && (
          <Link
            href="/today"
            className="inline-flex h-10 items-center rounded-full border border-input bg-card px-4 text-sm font-medium hover:bg-muted"
          >
            Open today&apos;s run
          </Link>
        )}
      </div>

      {/* Calendar + Booking side-by-side */}
      <div className={cn("grid gap-6", canBook ? "lg:grid-cols-12" : "max-w-xl")}>
        <div className={cn(canBook ? "lg:col-span-5" : "")}>
          <MonthCalendar
            year={calYear}
            monthIndex={calMonth}
            selectedDate={selectedDate}
            todayIso={todayIso}
            countsByDate={countsByDate}
            onChangeMonth={(y, m) => {
              setCalYear(y);
              setCalMonth(m);
            }}
            onSelectDate={(iso) => {
              setSelectedDate(iso);
              setPicked(null);
            }}
          />
        </div>

        {canBook && (
          <section className="space-y-5 rounded-3xl border bg-card p-5 sm:p-6 lg:col-span-7">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-lg font-semibold">
                <CalendarPlus className="size-5 text-brand-olive" />
                Book a session
              </h2>
              <span className="text-xs font-medium text-muted-foreground">
                {fmtReadableDate(selectedDate)}
              </span>
            </div>

            {isStaff && (
              <div className="space-y-1.5">
                <Label>Learner</Label>
                <Select
                  value={learnerId}
                  items={Object.fromEntries(
                    learners.map((l) => [l.id, `${l.full_name} (${l.course_name})`])
                  )}
                  onValueChange={(v) => {
                    const id = v ?? "";
                    setLearnerId(id);
                    setPicked(null);
                    const found = learners.find((l) => l.id === id);
                    if (found) {
                      const isScooter = found.course_name.toLowerCase().includes("two-wheeler");
                      setVehicleType(isScooter ? "SCOOTER" : "CAR");
                      if (found.pickup_address) {
                        setPickupAddress(found.pickup_address);
                        setPickupRequired(true);
                      }
                    }
                  }}
                >
                  <SelectTrigger className="w-full rounded-xl">
                    <SelectValue placeholder="Choose a learner" />
                  </SelectTrigger>
                  <SelectContent>
                    {learners.map((l) => (
                      <SelectItem key={l.id} value={l.id}>
                        {l.full_name} ({l.course_name})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {selectedLearner?.prefers_female_instructor && (
                  <p className="text-xs text-brand-olive">
                    Prefers a female instructor — slots are filtered automatically.
                  </p>
                )}
              </div>
            )}

            {learnerReady && progressQuery.data && !noCourse && (
              <div className="flex flex-wrap gap-2 text-xs">
                <span className="rounded-full bg-muted px-3 py-1">
                  {done} done
                </span>
                <span className="rounded-full bg-muted px-3 py-1">
                  {bookedHours} booked (this month)
                </span>
                <span
                  className={cn(
                    "rounded-full px-3 py-1 font-semibold",
                    left > 0
                      ? "bg-accent text-accent-foreground"
                      : "bg-destructive/10 text-destructive"
                  )}
                >
                  {left > 0
                    ? `${left} hours left of ${total}`
                    : "No course hours left · extra ₹450/hr"}
                </span>
              </div>
            )}

            <div className={cn("grid gap-4 sm:grid-cols-2", noCourse && "hidden")}>
              <div className="space-y-1.5">
                <Label>Vehicle type</Label>
                <div className="flex gap-2">
                  {(["CAR", "SCOOTER"] as const).map((vt) => (
                    <button
                      key={vt}
                      type="button"
                      onClick={() => {
                        setVehicleType(vt);
                        setPicked(null);
                      }}
                      className={cn(
                        "flex-1 rounded-full border px-4 py-1.5 text-sm font-medium transition-colors",
                        vehicleType === vt
                          ? "border-primary bg-primary text-primary-foreground"
                          : "hover:bg-muted"
                      )}
                    >
                      {vt === "CAR" ? "Car" : "Scooter"}
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-1.5">
                <Label>Duration</Label>
                <div className="flex flex-wrap gap-1.5">
                  {LENGTHS.map((h) => (
                    <button
                      key={h}
                      type="button"
                      onClick={() => {
                        setHours(h);
                        setPicked(null);
                      }}
                      className={cn(
                        "rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors",
                        h === hours
                          ? "border-primary bg-primary text-primary-foreground"
                          : "hover:bg-muted"
                      )}
                    >
                      {h}h
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {isStaff && (
              <div className="space-y-2">
                <label className="flex cursor-pointer items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={pickupRequired}
                    onChange={(e) => setPickupRequired(e.target.checked)}
                  />
                  <span>Home pickup required</span>
                </label>
                {pickupRequired && (
                  <Input
                    value={pickupAddress}
                    onChange={(e) => setPickupAddress(e.target.value)}
                    placeholder="Pickup address or landmark"
                    className="rounded-xl"
                  />
                )}
              </div>
            )}

            <div className="space-y-2">
              <Label>Available times</Label>
              {isLearner && progressQuery.data && (progressQuery.data.has_course === false || justPaid) ? (
                <ChooseCourseCard
                  requested={progressQuery.data?.course_requested ?? ""}
                  onPaid={() => setJustPaid(true)}
                />
              ) : isPastDate ? (
                <p className="text-sm text-muted-foreground">
                  Past date selected — viewing history in the day plan below. Pick today or a future date to book.
                </p>
              ) : !learnerReady ? (
                <p className="text-sm text-muted-foreground">
                  Choose a learner first to see matching free slots.
                </p>
              ) : slotsQuery.isLoading ? (
                <Skeleton className="h-12 w-full rounded-xl" />
              ) : slots.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No free slots on this date for {hours}h ({vehicleType.toLowerCase()}). Try another date or shorter duration.
                </p>
              ) : null}
              {!slotsQuery.isLoading && slots.length === 0 && isLearner && !isPastDate && !justPaid && progressQuery.data?.has_course !== false && (
                <WaitlistButton date={selectedDate} hours={hours} />
              )}
              {isPastDate || !learnerReady || slotsQuery.isLoading || slots.length === 0 || (isLearner && (progressQuery.data?.has_course === false || justPaid)) ? null : (
                <div className="grid gap-2 sm:grid-cols-2">
                  {slots.map((s) => (
                    <button
                      key={s.start}
                      type="button"
                      onClick={() => setPicked(s)}
                      className={cn(
                        "rounded-2xl border px-3.5 py-2.5 text-left text-sm transition-colors",
                        picked?.start === s.start
                          ? "border-primary bg-primary text-primary-foreground"
                          : "bg-background hover:border-foreground/40 hover:bg-muted"
                      )}
                    >
                      <p className="font-semibold tabular-nums">
                        {fmtTime(s.start)} – {fmtTime(s.end)}
                      </p>
                      {(s.instructor_name || s.vehicle_name) && (
                        <p className="mt-0.5 truncate text-xs opacity-80">
                          {s.instructor_name ?? "Instructor"} · {s.vehicle_name ?? "Vehicle"}
                          {isStaff && s.free_instructors && s.free_instructors > 1
                            ? ` (+${s.free_instructors - 1} more free)`
                            : ""}
                        </p>
                      )}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {picked && (
              <div className="space-y-3 rounded-2xl bg-muted px-4 py-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="text-sm">
                    <p className="font-semibold">
                      {fmtTime(picked.start)} – {fmtTime(picked.end)} ({hours}h)
                      {kind === "EXTRA" && (
                        <span className="text-destructive"> · ₹{450 * hours} extra</span>
                      )}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {picked.instructor_name} · {picked.vehicle_name}
                    </p>
                  </div>
                  <Button
                    className="rounded-full"
                    disabled={bookMutation.isPending}
                    onClick={() => bookMutation.mutate(picked)}
                  >
                    {bookMutation.isPending ? "Booking..." : "Confirm booking"}
                  </Button>
                </div>

                {(isStaff || (picked.available_vehicles?.length ?? 0) > 0) && (
                  <div className="grid gap-2 border-t border-border/60 pt-2.5 sm:grid-cols-2">
                    {isStaff && (
                      <select
                        aria-label="Choose instructor"
                        value={manualInstructorId || picked.instructor_id}
                        onChange={(e) => setManualInstructorId(e.target.value)}
                        className="h-9 rounded-xl border border-input bg-background px-2.5 text-xs"
                      >
                        {(instructorsQuery.data?.results ?? []).map((inst) => (
                          <option key={inst.user_id} value={inst.user_id}>
                            {inst.full_name}
                            {inst.gender === "FEMALE" ? " (Female)" : ""}
                          </option>
                        ))}
                      </select>
                    )}
                    <select
                      aria-label="Choose car"
                      value={manualVehicleId || picked.vehicle_id}
                      onChange={(e) => setManualVehicleId(e.target.value)}
                      className="h-9 rounded-xl border border-input bg-background px-2.5 text-xs"
                    >
                      {(picked.available_vehicles && picked.available_vehicles.length > 0
                        ? picked.available_vehicles
                        : (vehiclesQuery.data ?? []).filter((v) => v.vehicle_type === vehicleType)
                      ).map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.name} — {v.make_model} ({v.fuel_type ?? "PETROL"} · ~₹
                          {Math.round((v.fuel_cost_per_hour_paise ?? 0) / 100)}/hr fuel)
                        </option>
                      ))}
                    </select>
                  </div>
                )}
              </div>
            )}
          </section>
        )}
      </div>

      {/* Unified Day Plan for the selected calendar date */}
      <DayPlan
        selectedDate={selectedDate}
        lessons={dayLessons}
        loading={monthLessonsQuery.isLoading}
        canCancel={isStaff || isLearner}
        isStaff={isStaff}
        instructorFilter={instructorFilter}
        instructorOptions={instructorOptions}
        onChangeInstructorFilter={setInstructorFilter}
        onCancel={(id) => cancelMutation.mutate(id)}
        onNoShow={(id) => noShowMutation.mutate(id)}
      />
    </div>
  );
}

function DayPlan({
  selectedDate,
  lessons,
  loading,
  canCancel,
  isStaff,
  instructorFilter,
  instructorOptions,
  onChangeInstructorFilter,
  onCancel,
  onNoShow,
}: {
  selectedDate: string;
  lessons: LessonRow[];
  loading: boolean;
  canCancel: boolean;
  isStaff: boolean;
  instructorFilter: string;
  instructorOptions: [string, string][];
  onChangeInstructorFilter: (val: string) => void;
  onCancel: (id: string) => void;
  onNoShow: (id: string) => void;
}) {
  const [open, setOpen] = useState<LessonRow | null>(null);
  const visible = lessons.filter((l) => l.status !== "CANCELLED");

  const rows = new Map<string, LessonRow[]>();
  for (const l of visible) {
    rows.set(l.instructor_name, [...(rows.get(l.instructor_name) ?? []), l]);
  }
  const hourMarks = Array.from(
    { length: DAY_LAST_HOUR - DAY_FIRST_HOUR },
    (_, i) => DAY_FIRST_HOUR + i
  );
  const bookedHours = visible
    .filter((l) => l.status === "SCHEDULED")
    .reduce((s, l) => s + hoursOf(l), 0);

  return (
    <section className="space-y-3">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold tracking-tight">
            Day plan — {fmtReadableDate(selectedDate)}
          </h2>
          <p className="text-sm text-muted-foreground">
            {visible.length} session(s) · {bookedHours} hour(s) scheduled{isStaff ? ` · ${rows.size} instructor(s)` : ""}
          </p>
        </div>
        {isStaff && instructorOptions.length > 0 && (
          <div className="w-56">
            <select
              value={instructorFilter}
              onChange={(e) => onChangeInstructorFilter(e.target.value)}
              className="h-10 w-full rounded-xl border border-input bg-card px-3 text-sm"
            >
              <option value="ALL">All instructors</option>
              {instructorOptions.map(([id, name]) => (
                <option key={id} value={id}>
                  {name}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {loading ? (
        <Skeleton className="h-40 w-full rounded-3xl" />
      ) : rows.size === 0 ? (
        <p className="rounded-3xl border bg-card px-5 py-8 text-sm text-muted-foreground">
          No sessions scheduled for {fmtReadableDate(selectedDate)}.
        </p>
      ) : (
        <div className="overflow-x-auto rounded-3xl border bg-card">
          <div style={{ minWidth: 180 + hourMarks.length * HOUR_PX }}>
            <div className="flex border-b text-xs text-muted-foreground">
              <div className="w-[180px] shrink-0 px-4 py-2 font-medium">
                Instructor
              </div>
              {hourMarks.map((h) => (
                <div
                  key={h}
                  style={{ width: HOUR_PX }}
                  className="shrink-0 border-l px-1.5 py-2 tabular-nums"
                >
                  {h > 12 ? `${h - 12} pm` : h === 12 ? "12 pm" : `${h} am`}
                </div>
              ))}
            </div>
            {Array.from(rows.entries()).map(([name, items]) => (
              <div key={name} className="flex border-b last:border-b-0">
                <div className="w-[180px] shrink-0 truncate px-4 py-3 text-sm font-medium">
                  {name}
                </div>
                <div
                  className="relative h-14 shrink-0"
                  style={{ width: hourMarks.length * HOUR_PX }}
                >
                  {hourMarks.map((h, i) => (
                    <div
                      key={h}
                      className="absolute inset-y-0 border-l"
                      style={{ left: i * HOUR_PX }}
                    />
                  ))}
                  {items.map((l) => {
                    const s = new Date(l.start);
                    const offset =
                      (s.getHours() + s.getMinutes() / 60 - DAY_FIRST_HOUR) *
                      HOUR_PX;
                    const width =
                      ((new Date(l.end).getTime() - s.getTime()) / 3_600_000) *
                      HOUR_PX;
                    const done = l.status === "COMPLETED";
                    return (
                      <button
                        key={l.id}
                        type="button"
                        onClick={() => setOpen(l)}
                        title={`${l.learner_name} · ${fmtTime(l.start)}–${fmtTime(l.end)}`}
                        className={cn(
                          "absolute bottom-1.5 top-1.5 overflow-hidden rounded-xl px-2 text-left text-[11px] leading-tight",
                          l.status === "SCHEDULED" &&
                            "bg-primary text-primary-foreground",
                          done && "bg-muted text-muted-foreground",
                          l.status === "LATE_CANCELLED" &&
                            "bg-destructive/10 text-destructive"
                        )}
                        style={{ left: offset + 2, width: width - 4 }}
                      >
                        <span className="block truncate pt-1 font-semibold">
                          {l.learner_name}
                        </span>
                        <span className="block truncate opacity-80">
                          {fmtTime(l.start)} · {l.vehicle_name}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {open && (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border bg-card px-5 py-4">
          <div className="space-y-1 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold">{open.learner_name}</span>
              <Badge variant="outline" className="rounded-full">
                {open.kind}
              </Badge>
              <StatusBadge status={open.status} />
            </div>
            <p className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-1 tabular-nums">
                <Clock className="size-3.5" />
                {fmtTime(open.start)} – {fmtTime(open.end)} ({hoursOf(open)}h)
              </span>
              <span className="inline-flex items-center gap-1">
                <User className="size-3.5" />
                {open.instructor_name}
              </span>
              <span className="inline-flex items-center gap-1">
                <Car className="size-3.5" />
                {open.vehicle_name}
                {open.vehicle_registration ? ` (${open.vehicle_registration})` : ""}
              </span>
              {(open.pickup_stop_name || open.pickup_address) && (
                <span className="inline-flex items-center gap-1">
                  <MapPin className="size-3.5 text-brand-olive" />
                  {open.pickup_stop_name || open.pickup_address}
                </span>
              )}
            </p>
          </div>
          <div className="flex gap-2">
            {isStaff && open.status === "SCHEDULED" && (
              <Button
                size="sm"
                variant="outline"
                className="rounded-full"
                onClick={() => {
                  if (!window.confirm("Mark this lesson as a no-show? The lesson hour will be used up.")) return;
                  onNoShow(open.id);
                  setOpen(null);
                }}
              >
                No-show
              </Button>
            )}
            {canCancel && open.status === "SCHEDULED" && (
              <Button
                size="sm"
                variant="outline"
                className="rounded-full text-destructive"
                onClick={() => {
                  const hoursAway = (new Date(open.start).getTime() - Date.now()) / 3_600_000;
                  const warn =
                    hoursAway < 3
                      ? "This lesson starts in under 3 hours, so it counts as a late cancellation and the hours are used up. Cancel anyway?"
                      : "Cancel this lesson? Your hours go back to your course.";
                  if (!window.confirm(warn)) return;
                  onCancel(open.id);
                  setOpen(null);
                }}
              >
                <XCircle className="size-4" /> Cancel session
              </Button>
            )}
            <Button
              size="sm"
              variant="ghost"
              className="rounded-full"
              onClick={() => setOpen(null)}
            >
              Close
            </Button>
          </div>
        </div>
      )}
    </section>
  );
}

export default function SchedulePage() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "LEARNER", "PARENT", "INSTRUCTOR"]}>
      <ScheduleContent />
    </RequireRole>
  );
}
