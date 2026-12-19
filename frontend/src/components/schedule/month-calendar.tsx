"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function toIsoDate(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(
    d.getDate()
  ).padStart(2, "0")}`;
}

export function istTodayIso(): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date());
}

export function monthBoundsIso(year: number, monthIndex: number) {
  const first = new Date(year, monthIndex, 1);
  const last = new Date(year, monthIndex + 1, 0);
  return { from: toIsoDate(first), to: toIsoDate(last) };
}

export function MonthCalendar({
  year,
  monthIndex,
  selectedDate,
  todayIso,
  countsByDate,
  onChangeMonth,
  onSelectDate,
}: {
  year: number;
  monthIndex: number;
  selectedDate: string;
  todayIso: string;
  countsByDate: Record<string, number>;
  onChangeMonth: (year: number, monthIndex: number) => void;
  onSelectDate: (isoDate: string) => void;
}) {
  const firstOfMonth = new Date(year, monthIndex, 1);
  const daysInMonth = new Date(year, monthIndex + 1, 0).getDate();
  // Monday-first offset (0 = Mon ... 6 = Sun)
  const leadingBlanks = (firstOfMonth.getDay() + 6) % 7;

  const cells: (Date | null)[] = [
    ...Array.from({ length: leadingBlanks }, () => null),
    ...Array.from({ length: daysInMonth }, (_, i) => new Date(year, monthIndex, i + 1)),
  ];

  const monthTitle = new Intl.DateTimeFormat("en-IN", {
    month: "long",
    year: "numeric",
  }).format(firstOfMonth);

  function goPrev() {
    if (monthIndex === 0) onChangeMonth(year - 1, 11);
    else onChangeMonth(year, monthIndex - 1);
  }

  function goNext() {
    if (monthIndex === 11) onChangeMonth(year + 1, 0);
    else onChangeMonth(year, monthIndex + 1);
  }

  function goToday() {
    const [y, m] = todayIso.split("-").map(Number);
    onChangeMonth(y, m - 1);
    onSelectDate(todayIso);
  }

  return (
    <div className="rounded-3xl border bg-card p-4 sm:p-5">
      <div className="mb-4 flex items-center justify-between gap-2">
        <h2 className="text-base font-semibold">{monthTitle}</h2>
        <div className="flex items-center gap-1.5">
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="h-8 rounded-full px-3 text-xs"
            onClick={goToday}
          >
            Today
          </Button>
          <Button
            type="button"
            variant="outline"
            size="icon-sm"
            className="rounded-full"
            onClick={goPrev}
            aria-label="Previous month"
          >
            <ChevronLeft className="size-4" />
          </Button>
          <Button
            type="button"
            variant="outline"
            size="icon-sm"
            className="rounded-full"
            onClick={goNext}
            aria-label="Next month"
          >
            <ChevronRight className="size-4" />
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-7 gap-1 text-center text-[11px] font-medium text-muted-foreground">
        {WEEKDAYS.map((wd) => (
          <div key={wd} className="py-1">
            {wd}
          </div>
        ))}
      </div>

      <div className="mt-1 grid grid-cols-7 gap-1">
        {cells.map((cell, idx) => {
          if (!cell) return <div key={`b-${idx}`} className="h-12" />;
          const iso = toIsoDate(cell);
          const isSelected = iso === selectedDate;
          const isToday = iso === todayIso;
          const isPast = iso < todayIso;
          const count = countsByDate[iso] ?? 0;

          return (
            <button
              key={iso}
              type="button"
              onClick={() => onSelectDate(iso)}
              className={cn(
                "flex h-12 flex-col items-center justify-center rounded-2xl border text-sm transition-colors",
                isSelected
                  ? "border-primary bg-primary font-semibold text-primary-foreground"
                  : isToday
                  ? "border-brand-olive bg-accent/40 font-semibold text-foreground"
                  : isPast
                  ? "border-transparent text-muted-foreground hover:bg-muted"
                  : "border-transparent hover:border-border hover:bg-muted"
              )}
            >
              <span className="leading-none tabular-nums">{cell.getDate()}</span>
              {count > 0 && (
                <span
                  className={cn(
                    "mt-1 rounded-full px-1.5 text-[10px] font-semibold leading-tight tabular-nums",
                    isSelected
                      ? "bg-accent text-accent-foreground"
                      : "bg-muted text-foreground"
                  )}
                >
                  {count}
                </span>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
