"use client";

import { useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Plus } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { useCreateEnquiry } from "@/lib/crm";
import type { Course, EnquirySource, PaginatedResponse } from "@/lib/types";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

const SOURCE_OPTIONS: readonly { value: EnquirySource; label: string }[] = [
  { value: "CALL", label: "Call" },
  { value: "MISSED_CALL", label: "Missed call" },
  { value: "WHATSAPP", label: "WhatsApp" },
  { value: "WALK_IN", label: "Walk-in" },
  { value: "WEBSITE", label: "Website" },
  { value: "GOOGLE", label: "Google" },
  { value: "REFERRAL", label: "Referral" },
];

const SOURCE_LABELS = Object.fromEntries(
  SOURCE_OPTIONS.map((o) => [o.value, o.label])
);

const NO_COURSE = "__NONE__";

export function QuickAddDialog() {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [source, setSource] = useState<EnquirySource>("CALL");
  const [courseId, setCourseId] = useState<string>(NO_COURSE);
  const [error, setError] = useState<string | null>(null);

  const createMutation = useCreateEnquiry();
  const coursesQuery = useQuery<PaginatedResponse<Course>, ApiError>({
    queryKey: ["courses"],
    queryFn: () => apiFetch<PaginatedResponse<Course>>("/api/courses"),
  });

  const courses = coursesQuery.data?.results ?? [];
  const courseLabels = Object.fromEntries([
    [NO_COURSE, "Not sure yet"],
    ...courses.map((c) => [c.id, c.name]),
  ]);

  function reset() {
    setName("");
    setPhone("");
    setSource("CALL");
    setCourseId(NO_COURSE);
    setError(null);
  }

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    createMutation.mutate(
      {
        name: name.trim(),
        phone: phone.trim(),
        source,
        course_interest: courseId === NO_COURSE ? null : courseId,
      },
      {
        onSuccess: (enq) => {
          toast.success(`Saved ${enq.name} (${enq.phone})`);
          reset();
          setOpen(false);
        },
        onError: (err) => {
          setError(err.message);
        },
      }
    );
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (!next) setError(null);
      }}
    >
      <DialogTrigger
        render={
          <Button className="rounded-full bg-primary pl-4 pr-2 text-primary-foreground hover:bg-primary/90" />
        }
      >
        <Plus className="size-4" />
        <span>Quick add</span>
        <span className="ml-1 inline-flex size-6 items-center justify-center rounded-full bg-white text-primary">
          <ArrowUpRight className="size-3.5" />
        </span>
      </DialogTrigger>
      <DialogContent className="rounded-3xl sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Quick add enquiry</DialogTitle>
          <DialogDescription>
            Log a call, missed call, WhatsApp or walk-in. Existing phone numbers
            join their open enquiry automatically.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="qa-name">Name</Label>
            <Input
              id="qa-name"
              required
              autoFocus
              placeholder="e.g. Riya Kulkarni"
              value={name}
              onChange={(e) => setName(e.target.value)}
              disabled={createMutation.isPending}
              className="rounded-xl"
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="qa-phone">Mobile number</Label>
            <Input
              id="qa-phone"
              required
              inputMode="tel"
              placeholder="9876543210"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              disabled={createMutation.isPending}
              className="rounded-xl"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="qa-source">Source</Label>
              <Select
                value={source}
                items={SOURCE_LABELS}
                onValueChange={(v) => {
                  if (v) setSource(v as EnquirySource);
                }}
                disabled={createMutation.isPending}
              >
                <SelectTrigger id="qa-source" className="w-full rounded-xl">
                  <SelectValue placeholder="Source" />
                </SelectTrigger>
                <SelectContent>
                  {SOURCE_OPTIONS.map((opt) => (
                    <SelectItem key={opt.value} value={opt.value}>
                      {opt.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="qa-course">Course</Label>
              <Select
                value={courseId}
                items={courseLabels}
                onValueChange={(v) => setCourseId(v ?? NO_COURSE)}
                disabled={createMutation.isPending}
              >
                <SelectTrigger id="qa-course" className="w-full rounded-xl">
                  <SelectValue placeholder="Course" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={NO_COURSE}>Not sure yet</SelectItem>
                  {courses.map((c) => (
                    <SelectItem key={c.id} value={c.id}>
                      {c.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          {error && (
            <p
              role="alert"
              className="rounded-xl border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
            >
              {error}
            </p>
          )}

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              className="rounded-full"
              onClick={() => setOpen(false)}
              disabled={createMutation.isPending}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              className="rounded-full"
              disabled={createMutation.isPending}
            >
              {createMutation.isPending ? "Saving..." : "Save enquiry"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
