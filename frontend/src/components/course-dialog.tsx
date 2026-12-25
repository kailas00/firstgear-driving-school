"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import type { Course } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

/** The owner sets what a course costs. Learners who already joined keep the price they agreed to. */
export function CourseDialog({ course }: { course: Course }) {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const save = useMutation<unknown, ApiError, FormData>({
    mutationFn: (f) =>
      apiFetch(`/api/courses/${course.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          name: String(f.get("name")).trim(),
          price_paise: Math.round(Number(f.get("price")) * 100),
          extra_lesson_price_paise: Math.round(Number(f.get("extra")) * 100),
          ...(course.lesson_count !== null ? { lesson_count: Number(f.get("hours")) } : {}),
          is_active: f.get("is_active") === "on",
        }),
      }),
    onSuccess: () => {
      toast.success("Saved.");
      setOpen(false);
      qc.invalidateQueries({ queryKey: ["courses"] });
    },
    onError: (e) => toast.error(e.message),
  });
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button size="sm" variant="ghost" className="rounded-full" />}>Edit</DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate(new FormData(e.currentTarget));
          }}
        >
          <DialogHeader>
            <DialogTitle>Edit {course.name}</DialogTitle>
          </DialogHeader>
          <div className="space-y-1.5">
            <Label htmlFor="c-name">Name</Label>
            <Input id="c-name" name="name" required defaultValue={course.name} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="c-price">Price before GST (₹)</Label>
              <Input id="c-price" name="price" type="number" min={1} step="0.01" required defaultValue={course.price_paise / 100} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="c-extra">Extra hour (₹)</Label>
              <Input id="c-extra" name="extra" type="number" min={0} step="0.01" required defaultValue={course.extra_lesson_price_paise / 100} />
            </div>
            {course.lesson_count !== null && (
              <div className="space-y-1.5">
                <Label htmlFor="c-hours">Hours</Label>
                <Input id="c-hours" name="hours" type="number" min={1} max={200} required defaultValue={course.lesson_count} />
              </div>
            )}
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" name="is_active" defaultChecked={course.is_active} />
            Learners can choose this course
          </label>
          <p className="text-xs text-muted-foreground">Learners who already joined keep their price and hours.</p>
          <DialogFooter>
            <Button type="submit" className="rounded-full" disabled={save.isPending}>Save</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
