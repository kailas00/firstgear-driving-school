"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarPlus, Clock, XCircle } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { NeedsNewTimeCard } from "@/components/rescheduling/needs-new-time-card";
import { WaitlistButton } from "@/components/rescheduling/waitlist-button";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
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
import { useT } from "@/lib/i18n";

interface LessonRow {
  id: string;
  learner: string | null;
  learner_name: string;
  instructor_name: string;
  vehicle_name: string;
  vehicle_type: string;
  start: string;
  end: string;
  kind: string;
  status: string;
}

interface SlotOption {
  start: string;
  end: string;
  instructor_id: string;
  vehicle_id: string;
}

interface ProgressResponse {
  lessons_used: number;
  lessons_total: number;
}

const DAY_FIRST_HOUR = 6;
const DAY_LAST_HOUR = 20;
const HOUR_PX = 64;
const LENGTHS = [1, 2, 3];

function localIso(d: Date) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
function addDays(n: number) {
  const d = new Date();
  d.setDate(d.getDate() + n);
  return d;
}
const timeFmt = new Intl.DateTimeFormat("en-IN", {
  hour: "numeric",
  minute: "2-digit",
});
function time(iso: string) {
  return timeFmt.format(new Date(iso)).replace(":00", ":00").toLowerCase();
}
function hoursOf(l: { start: string; end: string }) {
  return Math.max(
    1,
    Math.ceil(
      (new Date(l.end).getTime() - new Date(l.start).getTime()) / 3_600_000,
    ),
  );
}
function dayLabel(d: Date, i: number, t: (s: string) => string) {
  if (i === 0) return t("Today");
  if (i === 1) return t("Tomorrow");
  return new Intl.DateTimeFormat("en-IN", {
    weekday: "short",
    day: "numeric",
  }).format(d);
}

function ScheduleContent() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const t = useT();
  const isStaff = me?.role === "OWNER" || me?.role === "STAFF";
  const isLearner = me?.role === "LEARNER";

  const days = useMemo(
    () => Array.from({ length: 7 }, (_, i) => addDays(i)),
    [],
  );
  const [dayIndex, setDayIndex] = useState(1);
  const [hours, setHours] = useState(1);
  const [learnerId, setLearnerId] = useState("");
  const [picked, setPicked] = useState<SlotOption | null>(null);
  const [planDay, setPlanDay] = useState(1);
  const date = localIso(days[dayIndex]);

  const learnersQuery = useQuery<{ id: string; full_name: string; course_name: string }[], ApiError>({
    queryKey: ["learners", "overview"],
    queryFn: () => apiFetch("/api/learners/overview"),
    enabled: isStaff,
  });
  const learners = (learnersQuery.data ?? []).filter((l) => l.course_name);
  const learnerReady = isLearner || (isStaff && Boolean(learnerId));

  const upcomingQuery = useQuery<LessonRow[], ApiError>({
    queryKey: ["lessons-list"],
    queryFn: () =>
      apiFetch<LessonRow[]>(
        `/api/lessons?from=${localIso(addDays(0))}&to=${localIso(addDays(30))}`,
      ),
  });
  const progressQuery = useQuery<ProgressResponse, ApiError>({
    queryKey: ["learner-progress", isStaff ? learnerId : "me"],
    queryFn: () =>
      apiFetch<ProgressResponse>(
        isStaff
          ? `/api/learners/${learnerId}/progress`
          : "/api/learners/me/progress",
      ),
    enabled: learnerReady,
  });

  const forLearner = (upcomingQuery.data ?? []).filter(
    (l) => l.status === "SCHEDULED" && (!isStaff || l.learner === learnerId),
  );
  const bookedHours = forLearner
    .filter((l) => l.kind !== "EXTRA")
    .reduce((s, l) => s + hoursOf(l), 0);
  const total = progressQuery.data?.lessons_total ?? 0;
  const done = progressQuery.data?.lessons_used ?? 0;
  const left = Math.max(0, total - done - bookedHours);
  const kind = left > 0 ? "REGULAR" : "EXTRA";

  const slotsQuery = useQuery<SlotOption[], ApiError>({
    queryKey: ["lesson-slots", date, hours, learnerId],
    queryFn: () => {
      const sp = new URLSearchParams({
        date,
        vehicle_type: "CAR",
        hours: String(hours),
      });
      if (isStaff && learnerId) sp.set("learner_id", learnerId);
      return apiFetch<SlotOption[]>(`/api/lessons/slots?${sp.toString()}`);
    },
    enabled: learnerReady,
  });

  const bookMutation = useMutation({
    mutationFn: (slot: SlotOption) =>
      apiFetch<LessonRow>("/api/lessons", {
        method: "POST",
        body: JSON.stringify({
          learner_id: isStaff ? learnerId : null,
          start: slot.start,
          vehicle_type: "CAR",
          instructor_id: slot.instructor_id,
          vehicle_id: slot.vehicle_id,
          kind,
          hours,
        }),
      }),
    onSuccess: (lesson) => {
      for (const key of [
        "lessons-list",
        "lesson-slots",
        "lessons-home",
        "lessons-day",
        "learner-progress",
        "learners",
      ]) {
        qc.invalidateQueries({ queryKey: [key] });
      }
      setPicked(null);
      toast.success(
        `${t("Booked")}: ${time(lesson.start)} – ${time(lesson.end)}`,
      );
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const cancelMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch<LessonRow>(`/api/lessons/${id}/cancel`, { method: "POST" }),
    onSuccess: (lesson) => {
      for (const key of [
        "lessons-list",
        "lesson-slots",
        "lessons-home",
        "lessons-day",
        "learner-progress",
      ]) {
        qc.invalidateQueries({ queryKey: [key] });
      }
      toast.success(
        lesson.status === "LATE_CANCELLED"
          ? t("Cancelled. Less than 3 hours' notice, so the hours still count.")
          : t("Cancelled. The hours are back."),
      );
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const slots = slotsQuery.data ?? [];

  return (
    <div className="space-y-8">
      {(isStaff || isLearner) && <NeedsNewTimeCard staffView={isStaff} />}
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">
          {isStaff ? t("Schedule") : t("Your lessons")}
        </h1>
        <p className="text-sm text-muted-foreground">
          {isStaff
            ? t("Book driving sessions and see each instructor's day.")
            : t(
                "Book a session from one hour to another. Each hour uses one of your course hours.",
              )}
        </p>
      </div>

      {/* Book a session */}
      {(isStaff || isLearner) && (
        <section className="space-y-5 rounded-3xl border bg-card p-5 sm:p-6">
          <h2 className="flex items-center gap-2 text-lg font-semibold">
            <CalendarPlus className="size-5 text-brand-olive" />{" "}
            {t("Book a session")}
          </h2>

          {isStaff && (
            <div className="max-w-sm space-y-1.5">
              <Label>{t("1. Who is learning?")}</Label>
              <Select
                value={learnerId}
                items={Object.fromEntries(
                  learners.map((l) => [l.id, l.full_name]),
                )}
                onValueChange={(v) => {
                  setLearnerId(v ?? "");
                  setPicked(null);
                }}
              >
                <SelectTrigger className="w-full rounded-xl">
                  <SelectValue placeholder={t("Choose a learner")} />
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

          {learnerReady && progressQuery.data && (
            <div className="flex flex-wrap gap-2 text-sm">
              <span className="rounded-full bg-muted px-3 py-1">
                {done} {t("hours done")}
              </span>
              <span className="rounded-full bg-muted px-3 py-1">
                {bookedHours} {t("hours booked")}
              </span>
              <span
                className={cn(
                  "rounded-full px-3 py-1 font-semibold",
                  left > 0
                    ? "bg-accent text-accent-foreground"
                    : "bg-destructive/10 text-destructive",
                )}
              >
                {left > 0
                  ? `${left} ${t("hours left")}`
                  : t("No course hours left · extra hours ₹450 each")}
              </span>
              <span className="px-1 py-1 text-muted-foreground">
                {t("of")} {total}
              </span>
            </div>
          )}

          <div className="space-y-2">
            <Label>{isStaff ? t("2. Which day?") : t("Which day?")}</Label>
            <div className="flex flex-wrap gap-2">
              {days.map((d, i) => (
                <button
                  key={i}
                  type="button"
                  onClick={() => {
                    setDayIndex(i);
                    setPicked(null);
                  }}
                  className={cn(
                    "rounded-full border px-4 py-1.5 text-sm font-medium transition-colors",
                    i === dayIndex
                      ? "border-primary bg-primary text-primary-foreground"
                      : "hover:bg-muted",
                  )}
                >
                  {dayLabel(d, i, t)}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Label>{isStaff ? t("3. How long?") : t("How long?")}</Label>
            <div className="flex flex-wrap gap-2">
              {LENGTHS.map((h) => (
                <button
                  key={h}
                  type="button"
                  onClick={() => {
                    setHours(h);
                    setPicked(null);
                  }}
                  className={cn(
                    "rounded-full border px-4 py-1.5 text-sm font-medium transition-colors",
                    h === hours
                      ? "border-primary bg-primary text-primary-foreground"
                      : "hover:bg-muted",
                  )}
                >
                  {h} {h === 1 ? t("hour") : t("hours")}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Label>
              {isStaff ? t("4. Pick a free time") : t("Pick a free time")}
            </Label>
            {!learnerReady ? (
              <p className="text-sm text-muted-foreground">
                {t("Choose a learner first.")}
              </p>
            ) : slotsQuery.isLoading ? (
              <Skeleton className="h-10 w-full rounded-xl" />
            ) : slots.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                {t(
                  "No free time that day for this length. Try another day or a shorter session.",
                )}
                {isLearner && <WaitlistButton date={date} hours={hours} />}
              </p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {slots.map((s) => (
                  <button
                    key={s.start}
                    type="button"
                    onClick={() => setPicked(s)}
                    className={cn(
                      "rounded-xl border px-3 py-2 text-sm tabular-nums transition-colors",
                      picked?.start === s.start
                        ? "border-primary bg-primary text-primary-foreground"
                        : "bg-background hover:bg-muted",
                    )}
                  >
                    {time(s.start)} – {time(s.end)}
                  </button>
                ))}
              </div>
            )}
          </div>

          {picked && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-muted px-4 py-3">
              <p className="text-sm">
                <span className="font-semibold">
                  {dayLabel(days[dayIndex], dayIndex, t)}, {time(picked.start)}{" "}
                  – {time(picked.end)}
                </span>{" "}
                · {hours} {hours === 1 ? t("hour") : t("hours")}
                {kind === "EXTRA" && (
                  <span className="text-destructive">
                    {" "}
                    · ₹{450 * hours} {t("extra")}
                  </span>
                )}
              </p>
              <Button
                className="rounded-full"
                disabled={bookMutation.isPending}
                onClick={() => bookMutation.mutate(picked)}
              >
                {bookMutation.isPending
                  ? t("Booking...")
                  : t("Book this session")}
              </Button>
            </div>
          )}
        </section>
      )}

      {isStaff ? (
        <DayPlan
          dayIndex={planDay}
          setDayIndex={setPlanDay}
          days={days}
          onCancel={(id) => cancelMutation.mutate(id)}
        />
      ) : (
        <section className="space-y-3">
          <h2 className="text-lg font-semibold">{t("Coming up")}</h2>
          {upcomingQuery.isLoading ? (
            <Skeleton className="h-24 w-full rounded-3xl" />
          ) : forLearner.length === 0 ? (
            <p className="rounded-3xl border bg-card px-5 py-6 text-sm text-muted-foreground">
              {t("Nothing booked yet. Pick a day and time above.")}
            </p>
          ) : (
            <ul className="divide-y rounded-3xl border bg-card">
              {forLearner.map((l) => (
                <li
                  key={l.id}
                  className="flex flex-wrap items-center justify-between gap-3 px-5 py-4"
                >
                  <div>
                    <p className="font-medium">
                      {new Intl.DateTimeFormat("en-IN", {
                        weekday: "short",
                        day: "numeric",
                        month: "short",
                      }).format(new Date(l.start))}
                      , {time(l.start)} – {time(l.end)}
                    </p>
                    <p className="text-sm text-muted-foreground">
                      {hoursOf(l)} {hoursOf(l) === 1 ? t("hour") : t("hours")} ·{" "}
                      {l.instructor_name} · {l.vehicle_name}
                    </p>
                  </div>
                  <Button
                    size="sm"
                    variant="ghost"
                    className="rounded-full text-destructive"
                    disabled={cancelMutation.isPending}
                    onClick={() => cancelMutation.mutate(l.id)}
                  >
                    <XCircle className="size-4" /> {t("Cancel")}
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  );
}

/** One row per instructor, hours across the top, each session drawn as a block. */
function DayPlan({
  dayIndex,
  setDayIndex,
  days,
  onCancel,
}: {
  dayIndex: number;
  setDayIndex: (i: number) => void;
  days: Date[];
  onCancel: (id: string) => void;
}) {
  const t = useT();
  const date = localIso(days[dayIndex]);
  const [open, setOpen] = useState<LessonRow | null>(null);
  const dayQuery = useQuery<LessonRow[], ApiError>({
    queryKey: ["lessons-day", date],
    queryFn: () =>
      apiFetch<LessonRow[]>(`/api/lessons?from=${date}&to=${date}`),
  });
  const lessons = (dayQuery.data ?? []).filter((l) => l.status !== "CANCELLED");
  const rows = new Map<string, LessonRow[]>();
  for (const l of lessons)
    rows.set(l.instructor_name, [...(rows.get(l.instructor_name) ?? []), l]);
  const hourMarks = Array.from(
    { length: DAY_LAST_HOUR - DAY_FIRST_HOUR },
    (_, i) => DAY_FIRST_HOUR + i,
  );
  const bookedHours = lessons
    .filter((l) => l.status === "SCHEDULED")
    .reduce((s, l) => s + hoursOf(l), 0);

  return (
    <section className="space-y-3">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">{t("Day plan")}</h2>
          <p className="text-sm text-muted-foreground">
            {lessons.length} {t("sessions")} · {bookedHours} {t("hours booked")}{" "}
            · {rows.size} {t("instructors busy")}
          </p>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {days.map((d, i) => (
            <button
              key={i}
              type="button"
              onClick={() => setDayIndex(i)}
              className={cn(
                "rounded-full border px-3 py-1 text-xs font-medium",
                i === dayIndex
                  ? "border-primary bg-primary text-primary-foreground"
                  : "hover:bg-muted",
              )}
            >
              {dayLabel(d, i, t)}
            </button>
          ))}
        </div>
      </div>

      {dayQuery.isLoading ? (
        <Skeleton className="h-40 w-full rounded-3xl" />
      ) : rows.size === 0 ? (
        <p className="rounded-3xl border bg-card px-5 py-6 text-sm text-muted-foreground">
          {t("No sessions booked that day.")}
        </p>
      ) : (
        <div className="overflow-x-auto rounded-3xl border bg-card">
          <div style={{ minWidth: 180 + hourMarks.length * HOUR_PX }}>
            <div className="flex border-b text-[11px] text-muted-foreground">
              <div className="w-[180px] shrink-0 px-4 py-2 font-semibold uppercase tracking-wider">
                {t("Instructor")}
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
                        title={`${l.learner_name} · ${time(l.start)}–${time(l.end)}`}
                        className={cn(
                          "absolute top-1.5 bottom-1.5 overflow-hidden rounded-xl px-2 text-left text-[11px] leading-tight",
                          l.status === "SCHEDULED" &&
                            "bg-primary text-primary-foreground",
                          done && "bg-muted text-muted-foreground",
                          l.status === "LATE_CANCELLED" &&
                            "bg-destructive/10 text-destructive",
                        )}
                        style={{ left: offset + 2, width: width - 4 }}
                      >
                        <span className="block truncate pt-1 font-semibold">
                          {l.learner_name}
                        </span>
                        <span className="block truncate opacity-80">
                          {time(l.start)}–{time(l.end)} · {l.vehicle_name}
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
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border bg-card px-4 py-3">
          <div className="text-sm">
            <p className="font-semibold">
              {open.learner_name} · {time(open.start)} – {time(open.end)} (
              {hoursOf(open)} {hoursOf(open) === 1 ? t("hour") : t("hours")})
            </p>
            <p className="flex items-center gap-2 text-muted-foreground">
              <Clock className="size-3.5" /> {open.instructor_name} ·{" "}
              {open.vehicle_name} <StatusBadge status={open.status} />
            </p>
          </div>
          <div className="flex gap-2">
            {open.status === "SCHEDULED" && (
              <Button
                size="sm"
                variant="outline"
                className="rounded-full text-destructive"
                onClick={() => {
                  onCancel(open.id);
                  setOpen(null);
                }}
              >
                <XCircle className="size-4" /> {t("Cancel session")}
              </Button>
            )}
            <Button
              size="sm"
              variant="ghost"
              className="rounded-full"
              onClick={() => setOpen(null)}
            >
              {t("Close")}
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
