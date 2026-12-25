"use client";

import { Clock, MapPin } from "lucide-react";
import { useT } from "@/lib/i18n";
import { lessonKind } from "@/lib/labels";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";

export interface ListedLesson {
  id: string;
  learner_name: string;
  instructor_name: string;
  vehicle_name: string;
  pickup_address?: string;
  pickup_stop_name?: string;
  start: string;
  end: string;
  kind: string;
  status: string;
}

const time = (iso: string) =>
  new Date(iso).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });

/** Lessons as a plain list, for people who look at their own lessons and not the whole school's. */
export function LessonList({
  lessons,
  showLearner = false,
  onCancel,
}: {
  lessons: ListedLesson[];
  showLearner?: boolean;
  onCancel?: (lesson: ListedLesson) => void;
}) {
  const t = useT();
  return (
    <ul className="divide-y rounded-3xl border bg-card">
      {lessons.map((l) => (
        <li key={l.id} className="flex flex-wrap items-center gap-x-5 gap-y-2 px-5 py-4 text-sm">
          <div className="w-40 shrink-0">
            <p className="font-semibold">
              {new Date(l.start).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" })}
            </p>
            <p className="flex items-center gap-1 text-xs tabular-nums text-muted-foreground">
              <Clock className="size-3" /> {time(l.start)} – {time(l.end)}
            </p>
          </div>
          <div className="min-w-40 flex-1">
            <p className="font-medium">
              {showLearner ? l.learner_name : l.instructor_name} · {l.vehicle_name}
            </p>
            <p className="flex items-center gap-1 text-xs text-muted-foreground">
              {(l.pickup_stop_name || l.pickup_address) && (
                <>
                  <MapPin className="size-3 shrink-0" /> {l.pickup_stop_name || l.pickup_address} ·{" "}
                </>
              )}
              {t(lessonKind(l.kind))}
            </p>
          </div>
          <StatusBadge status={l.status} />
          {onCancel && l.status === "SCHEDULED" && new Date(l.start) > new Date() && (
            <Button size="sm" variant="outline" className="rounded-full" onClick={() => onCancel(l)}>
              {t("Cancel")}
            </Button>
          )}
        </li>
      ))}
    </ul>
  );
}
