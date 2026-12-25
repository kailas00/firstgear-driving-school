"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { istTodayIso } from "@/components/schedule/month-calendar";
import { Button } from "@/components/ui/button";

/** The office moves a lesson: pick a day, then one of the times that are really free. */
export function MoveLesson({
  lesson,
  hours,
  onDone,
}: {
  lesson: { id: string; learner: string | null; vehicle_type: string };
  hours: number;
  onDone: () => void;
}) {
  const qc = useQueryClient();
  const [date, setDate] = useState(istTodayIso());
  const slots = useQuery<{ start: string; instructor_name?: string }[], ApiError>({
    queryKey: ["lesson-slots", "move", lesson.id, date],
    queryFn: () => {
      const q = new URLSearchParams({ date, vehicle_type: lesson.vehicle_type, hours: String(hours) });
      if (lesson.learner) q.set("learner_id", lesson.learner);
      return apiFetch(`/api/lessons/slots?${q}`);
    },
    enabled: Boolean(date),
  });
  const move = useMutation<unknown, ApiError, string>({
    mutationFn: (start) =>
      apiFetch(`/api/lessons/${lesson.id}/move`, { method: "POST", body: JSON.stringify({ start }) }),
    onSuccess: () => {
      toast.success("Lesson moved. The learner has been told.");
      qc.invalidateQueries();
      onDone();
    },
    onError: (e) => toast.error(e.message),
  });
  return (
    <div className="w-full space-y-3 border-t pt-4">
      <label className="flex flex-wrap items-center gap-3 text-sm font-medium">
        New day
        <input
          type="date"
          min={istTodayIso()}
          value={date}
          onChange={(e) => setDate(e.target.value)}
          className="h-10 rounded-xl border border-input bg-background px-3 text-sm"
        />
      </label>
      {slots.error && <p className="text-sm text-destructive">{slots.error.message}</p>}
      {slots.data?.length === 0 && (
        <p className="text-sm text-muted-foreground">Nothing free that day. Try another one.</p>
      )}
      <div className="flex flex-wrap gap-2">
        {slots.data?.map((s) => (
          <Button
            key={s.start}
            size="sm"
            variant="outline"
            className="rounded-full"
            disabled={move.isPending}
            onClick={() => move.mutate(s.start)}
          >
            {new Date(s.start).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" })}
            <span className="text-muted-foreground">{s.instructor_name}</span>
          </Button>
        ))}
      </div>
    </div>
  );
}
