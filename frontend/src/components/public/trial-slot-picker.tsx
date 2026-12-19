"use client";

import { useState } from "react";
import { CalendarDays, ChevronLeft, ChevronRight, Clock } from "lucide-react";
import { usePublicTrialSlots } from "@/lib/crm";
import type { TrialSlot } from "@/lib/types";
import { cn } from "@/lib/utils";

function formatDay(iso: string): string {
  const d = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
  }).format(d);
}

function formatMonthYear(year: number, month: number): string {
  return new Intl.DateTimeFormat("en-IN", {
    month: "long",
    year: "numeric",
  }).format(new Date(year, month, 1));
}

const WEEKDAYS = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"];

export function TrialSlotPicker({
  vehicleType,
  selected,
  onSelect,
}: {
  vehicleType: "CAR" | "SCOOTER";
  selected: { window_id: string; date: string } | null;
  onSelect: (slot: { window_id: string; date: string } | null) => void;
}) {
  const slotsQuery = usePublicTrialSlots(vehicleType);
  const slots = slotsQuery.data ?? [];
  const [pickedDate, setPickedDate] = useState<string | null>(null);
  const [viewMonth, setViewMonth] = useState<{ year: number; month: number } | null>(null);

  if (slotsQuery.isLoading) {
    return (
      <p className="text-sm text-muted-foreground">
        Loading available trial times...
      </p>
    );
  }

  if (slotsQuery.isError) {
    return (
      <p className="text-sm text-muted-foreground">
        Could not load trial times right now. You can still submit your enquiry
        and our team will call you to schedule.
      </p>
    );
  }

  if (slots.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">
        No open trial windows in the next 7 days. Submit the form and we will
        call you to fix a time.
      </p>
    );
  }

  const grouped = new Map<string, TrialSlot[]>();
  for (const slot of slots) {
    const list = grouped.get(slot.date) ?? [];
    list.push(slot);
    grouped.set(slot.date, list);
  }

  const dates = Array.from(grouped.keys()).sort();
  const firstOpenDate =
    dates.find((d) => (grouped.get(d) ?? []).some((s) => s.available)) ??
    dates[0];
  const activeDate =
    (selected?.date && grouped.has(selected.date) ? selected.date : null) ??
    (pickedDate && grouped.has(pickedDate) ? pickedDate : null) ??
    firstOpenDate;

  const activeParsed = new Date(`${activeDate}T00:00:00`);
  const year = viewMonth?.year ?? activeParsed.getFullYear();
  const month = viewMonth?.month ?? activeParsed.getMonth();

  // Full 1-month calendar grid (Sunday to Saturday rows covering the whole month).
  const monthStart = new Date(year, month, 1);
  const monthEnd = new Date(year, month + 1, 0);
  const gridStart = new Date(monthStart);
  gridStart.setDate(monthStart.getDate() - monthStart.getDay());
  const gridEnd = new Date(monthEnd);
  gridEnd.setDate(monthEnd.getDate() + (6 - monthEnd.getDay()));

  const cells: { iso: string; dayNum: number; inMonth: boolean }[] = [];
  for (const cur = new Date(gridStart); cur <= gridEnd; cur.setDate(cur.getDate() + 1)) {
    const y = cur.getFullYear();
    const m = String(cur.getMonth() + 1).padStart(2, "0");
    const d = String(cur.getDate()).padStart(2, "0");
    cells.push({
      iso: `${y}-${m}-${d}`,
      dayNum: cur.getDate(),
      inMonth: cur.getMonth() === month,
    });
  }

  const shiftMonth = (delta: number) => {
    const next = new Date(year, month + delta, 1);
    setViewMonth({ year: next.getFullYear(), month: next.getMonth() });
  };

  const daySlots = grouped.get(activeDate) ?? [];

  return (
    <div className="grid gap-4 sm:grid-cols-[280px_1fr]">
      {/* Full 1-month calendar */}
      <div className="rounded-2xl border bg-card p-3.5">
        <div className="mb-2.5 flex items-center justify-between">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-foreground">
            <CalendarDays className="size-3.5 text-brand-olive" />
            {formatMonthYear(year, month)}
          </span>
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => shiftMonth(-1)}
              aria-label="Previous month"
              className="flex size-6 items-center justify-center rounded-lg border text-muted-foreground hover:bg-muted hover:text-foreground"
            >
              <ChevronLeft className="size-3.5" />
            </button>
            <button
              type="button"
              onClick={() => shiftMonth(1)}
              aria-label="Next month"
              className="flex size-6 items-center justify-center rounded-lg border text-muted-foreground hover:bg-muted hover:text-foreground"
            >
              <ChevronRight className="size-3.5" />
            </button>
          </div>
        </div>

        <div className="grid grid-cols-7 gap-1 text-center text-[11px] font-semibold text-muted-foreground">
          {WEEKDAYS.map((w) => (
            <span key={w} className="py-1">
              {w}
            </span>
          ))}
        </div>

        <div className="mt-1 grid grid-cols-7 gap-1">
          {cells.map((cell) => {
            const list = grouped.get(cell.iso);
            const hasSlots = Boolean(list && list.length > 0);
            const hasOpen = Boolean(list?.some((s) => s.available));
            const isActive = cell.iso === activeDate;
            return (
              <button
                key={cell.iso}
                type="button"
                disabled={!hasSlots}
                onClick={() => {
                  setPickedDate(cell.iso);
                  if (selected && selected.date !== cell.iso) {
                    onSelect(null);
                  }
                }}
                aria-label={formatDay(cell.iso)}
                className={cn(
                  "flex h-8 w-full items-center justify-center rounded-xl text-xs font-medium tabular-nums transition-colors",
                  !cell.inMonth && !hasSlots && "cursor-default text-muted-foreground/25",
                  cell.inMonth && !hasSlots && "cursor-default text-muted-foreground/45",
                  hasSlots && !isActive && hasOpen && "bg-muted/70 text-foreground hover:bg-accent/60",
                  hasSlots && !isActive && !hasOpen && "text-muted-foreground line-through",
                  isActive && "bg-primary font-semibold text-primary-foreground"
                )}
              >
                {cell.dayNum}
              </button>
            );
          })}
        </div>
      </div>

      {/* Time slots for selected calendar day */}
      <div className="flex flex-col justify-between rounded-2xl border bg-card p-3.5">
        <div className="space-y-2.5">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-foreground">
              <Clock className="size-3.5 text-brand-olive" />
              {formatDay(activeDate)}
            </span>
            {selected && (
              <button
                type="button"
                onClick={() => onSelect(null)}
                className="text-xs font-medium text-muted-foreground underline underline-offset-2 hover:text-foreground"
              >
                Clear
              </button>
            )}
          </div>

          <div className="flex flex-wrap gap-2">
            {daySlots.map((slot) => {
              const isSelected =
                selected?.window_id === slot.window_id &&
                selected?.date === slot.date;
              return (
                <button
                  key={`${slot.window_id}-${slot.date}`}
                  type="button"
                  disabled={!slot.available}
                  onClick={() =>
                    onSelect(
                      isSelected
                        ? null
                        : { window_id: slot.window_id, date: slot.date }
                    )
                  }
                  className={cn(
                    "rounded-full border px-3.5 py-1.5 text-sm font-medium tabular-nums transition-colors",
                    !slot.available &&
                      "cursor-not-allowed border-border/60 bg-muted/60 text-muted-foreground/60 line-through",
                    slot.available &&
                      !isSelected &&
                      "border-border bg-background text-foreground hover:border-foreground/40",
                    isSelected &&
                      "border-primary bg-primary text-primary-foreground"
                  )}
                >
                  {slot.start_time}
                  {!slot.available ? " · Full" : ""}
                </button>
              );
            })}
          </div>
        </div>

        <p className="mt-3 text-[11px] text-muted-foreground">
          {selected
            ? `Selected: ${formatDay(selected.date)} at ${
                daySlots.find((s) => s.window_id === selected.window_id)
                  ?.start_time ?? ""
              }`
            : "Pick an available date on the calendar, then choose a time."}
        </p>
      </div>
    </div>
  );
}
