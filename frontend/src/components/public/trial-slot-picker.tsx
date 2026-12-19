"use client";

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

  return (
    <div className="space-y-3">
      {Array.from(grouped.entries()).map(([date, daySlots]) => (
        <div key={date} className="space-y-1.5">
          <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            {formatDay(date)}
          </p>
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
                      "border-border bg-card text-foreground hover:border-foreground/40",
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
      ))}
    </div>
  );
}
