"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { formatPaise } from "@/lib/money";
import { Button } from "@/components/ui/button";

interface PublicCourse {
  id: string;
  name: string;
  vehicle_type: "CAR" | "SCOOTER";
  price_paise: number;
  pricing: "PER_COURSE" | "PER_LESSON";
}

/** Staff put a learner on a course: this creates their hours and the course-fee bill. */
export function EnrollPanel({ learnerId, wanted }: { learnerId: string; wanted?: string }) {
  const qc = useQueryClient();
  const [courseId, setCourseId] = useState("");
  const [hours, setHours] = useState("5");
  const courses = useQuery<PublicCourse[]>({
    queryKey: ["public-courses"],
    queryFn: () => apiFetch<PublicCourse[]>("/api/crm/public/courses"),
  });
  const course = courses.data?.find((c) => c.id === courseId);
  const hourly = course?.pricing === "PER_LESSON";
  const total = course ? course.price_paise * (hourly ? Number(hours) || 0 : 1) : 0;

  const enroll = useMutation({
    mutationFn: () =>
      apiFetch(`/api/learners/${learnerId}/enroll`, {
        method: "POST",
        body: JSON.stringify({ course_id: courseId, ...(hourly ? { hours: Number(hours) } : {}) }),
      }),
    onSuccess: () => {
      toast.success("Course added and the fee bill is ready under Fees");
      qc.invalidateQueries();
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  return (
    <div className="space-y-3 rounded-2xl border border-dashed p-4">
      <div>
        <p className="text-sm font-semibold">Not on a course yet</p>
        <p className="text-xs text-muted-foreground">
          {wanted ? `They asked for ${wanted}. ` : ""}Pick the course they agreed to. This sets their
          hours and creates the fee bill.
        </p>
      </div>
      <div className="flex flex-wrap items-end gap-2">
        <label className="space-y-1 text-xs">
          <span className="text-muted-foreground">Course</span>
          <select
            value={courseId}
            onChange={(e) => setCourseId(e.target.value)}
            className="block h-9 min-w-48 rounded-xl border bg-background px-3 text-sm"
          >
            <option value="">Choose…</option>
            {(courses.data ?? []).map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
        {hourly && (
          <label className="space-y-1 text-xs">
            <span className="text-muted-foreground">Hours</span>
            <input
              inputMode="numeric"
              value={hours}
              onChange={(e) => setHours(e.target.value.replace(/\D/g, "").slice(0, 2))}
              className="block h-9 w-20 rounded-xl border bg-background px-3 text-sm"
            />
          </label>
        )}
        <Button
          className="rounded-full"
          disabled={!courseId || enroll.isPending || (hourly && !Number(hours))}
          onClick={() => enroll.mutate()}
        >
          {enroll.isPending ? "Saving…" : total ? `Add course · ${formatPaise(total)} + GST` : "Add course"}
        </Button>
      </div>
    </div>
  );
}
