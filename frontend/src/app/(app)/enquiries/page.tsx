"use client";

import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import type {
  Course,
  CreateEnquiryPayload,
  Enquiry,
  EnquirySource,
  PaginatedResponse,
} from "@/lib/types";
import { StatusBadge } from "@/components/status-badge";
import {
  TableEmptyState,
  TableErrorState,
  TableLoadingRows,
} from "@/components/table-states";
import { Badge } from "@/components/ui/badge";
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

const SOURCE_OPTIONS: readonly { value: EnquirySource; label: string }[] = [
  { value: "CALL", label: "Call" },
  { value: "WALK_IN", label: "Walk-in" },
  { value: "WHATSAPP", label: "WhatsApp" },
  { value: "WEBSITE", label: "Website" },
];

const SOURCE_LABEL_MAP: Record<string, string> = {
  CALL: "Call",
  WALK_IN: "Walk-in",
  WHATSAPP: "WhatsApp",
  WEBSITE: "Website",
};

const NO_COURSE_VALUE = "__NONE__";

function formatDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return iso;
  }
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(date);
}

function EnquiriesContent() {
  const queryClient = useQueryClient();
  const [dialogOpen, setDialogOpen] = useState(false);

  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [source, setSource] = useState<EnquirySource>("CALL");
  const [courseInterest, setCourseInterest] = useState<string>(NO_COURSE_VALUE);
  const [hasLearnerLicence, setHasLearnerLicence] = useState(false);
  const [preferredTime, setPreferredTime] = useState("");
  const [pickupAddress, setPickupAddress] = useState("");
  const [notes, setNotes] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const enquiriesQuery = useQuery<PaginatedResponse<Enquiry>, ApiError>({
    queryKey: ["enquiries"],
    queryFn: () => apiFetch<PaginatedResponse<Enquiry>>("/api/enquiries"),
  });

  const coursesQuery = useQuery<PaginatedResponse<Course>, ApiError>({
    queryKey: ["courses"],
    queryFn: () => apiFetch<PaginatedResponse<Course>>("/api/courses"),
  });

  const courses = coursesQuery.data?.results ?? [];
  const courseItems = Object.fromEntries([
    [NO_COURSE_VALUE, "No preference"],
    ...courses.map((course) => [course.id, course.name]),
  ]);

  function resetForm() {
    setName("");
    setPhone("");
    setSource("CALL");
    setCourseInterest(NO_COURSE_VALUE);
    setHasLearnerLicence(false);
    setPreferredTime("");
    setPickupAddress("");
    setNotes("");
    setFormError(null);
  }

  const createMutation = useMutation<Enquiry, ApiError, CreateEnquiryPayload>({
    mutationFn: (payload) =>
      apiFetch<Enquiry>("/api/enquiries", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["enquiries"] });
      toast.success("Enquiry created");
      resetForm();
      setDialogOpen(false);
    },
    onError: (error) => {
      setFormError(error.message);
      toast.error(error.message);
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    createMutation.mutate({
      name: name.trim(),
      phone: phone.trim(),
      source,
      course_interest:
        courseInterest === NO_COURSE_VALUE ? null : courseInterest,
      has_learner_licence: hasLearnerLicence,
      preferred_time: preferredTime.trim(),
      pickup_address: pickupAddress.trim(),
      notes: notes.trim(),
    });
  }

  const enquiries = enquiriesQuery.data?.results ?? [];
  const columnCount = 6;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Enquiries</h1>
          <p className="text-sm text-muted-foreground">
            Manage incoming driving school enquiries.
          </p>
        </div>

        <Dialog
          open={dialogOpen}
          onOpenChange={(open) => {
            setDialogOpen(open);
            if (!open) {
              setFormError(null);
            }
          }}
        >
          <DialogTrigger render={<Button />}>
            <Plus className="size-4" />
            <span>New enquiry</span>
          </DialogTrigger>
          <DialogContent className="sm:max-w-lg">
            <DialogHeader>
              <DialogTitle>New enquiry</DialogTitle>
              <DialogDescription>
                Add a new enquiry from a call, walk-in, WhatsApp, or website.
              </DialogDescription>
            </DialogHeader>

            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="enq-name">Name</Label>
                  <Input
                    id="enq-name"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    disabled={createMutation.isPending}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="enq-phone">Phone</Label>
                  <Input
                    id="enq-phone"
                    required
                    placeholder="+919876543210"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    disabled={createMutation.isPending}
                  />
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="enq-source">Source</Label>
                  <Select
                    value={source}
                    items={SOURCE_LABEL_MAP}
                    onValueChange={(value) => {
                      if (value) {
                        setSource(value as EnquirySource);
                      }
                    }}
                    disabled={createMutation.isPending}
                  >
                    <SelectTrigger id="enq-source" className="w-full">
                      <SelectValue placeholder="Select source" />
                    </SelectTrigger>
                    <SelectContent>
                      {SOURCE_OPTIONS.map((option) => (
                        <SelectItem key={option.value} value={option.value}>
                          {option.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="enq-course">Course interest</Label>
                  <Select
                    value={courseInterest}
                    items={courseItems}
                    onValueChange={(value) => {
                      setCourseInterest(value ?? NO_COURSE_VALUE);
                    }}
                    disabled={createMutation.isPending}
                  >
                    <SelectTrigger id="enq-course" className="w-full">
                      <SelectValue placeholder="Select course" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value={NO_COURSE_VALUE}>
                        No preference
                      </SelectItem>
                      {courses.map((course) => (
                        <SelectItem key={course.id} value={course.id}>
                          {course.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="enq-preferred-time">Preferred time</Label>
                  <Input
                    id="enq-preferred-time"
                    placeholder="Morning / Evening"
                    value={preferredTime}
                    onChange={(e) => setPreferredTime(e.target.value)}
                    disabled={createMutation.isPending}
                  />
                </div>
                <div className="flex items-end pb-1.5">
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={hasLearnerLicence}
                      onChange={(e) => setHasLearnerLicence(e.target.checked)}
                      disabled={createMutation.isPending}
                      className="size-4 rounded border-input accent-primary"
                    />
                    <span>Has learner licence</span>
                  </label>
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="enq-pickup">Pickup address</Label>
                <Input
                  id="enq-pickup"
                  value={pickupAddress}
                  onChange={(e) => setPickupAddress(e.target.value)}
                  disabled={createMutation.isPending}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="enq-notes">Notes</Label>
                <textarea
                  id="enq-notes"
                  rows={3}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  disabled={createMutation.isPending}
                  className="flex w-full rounded-lg border border-input bg-transparent px-2.5 py-2 text-sm outline-none transition-colors placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:cursor-not-allowed disabled:opacity-50"
                />
              </div>

              {formError && (
                <p
                  role="alert"
                  className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
                >
                  {formError}
                </p>
              )}

              <DialogFooter>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setDialogOpen(false)}
                  disabled={createMutation.isPending}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={createMutation.isPending}>
                  {createMutation.isPending ? "Saving..." : "Save enquiry"}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <div className="overflow-x-auto rounded-lg border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Phone</TableHead>
              <TableHead>Source</TableHead>
              <TableHead>Course</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Created</TableHead>
            </TableRow>
          </TableHeader>

          {enquiriesQuery.isLoading ? (
            <TableLoadingRows columns={columnCount} />
          ) : enquiriesQuery.isError ? (
            <TableErrorState
              columns={columnCount}
              message={enquiriesQuery.error?.message}
              onRetry={() => enquiriesQuery.refetch()}
            />
          ) : enquiries.length === 0 ? (
            <TableEmptyState columns={columnCount} />
          ) : (
            <TableBody>
              {enquiries.map((enquiry) => (
                <TableRow key={enquiry.id}>
                  <TableCell className="font-medium">{enquiry.name}</TableCell>
                  <TableCell>{enquiry.phone}</TableCell>
                  <TableCell>
                    <Badge variant="outline">
                      {SOURCE_LABEL_MAP[enquiry.source] ?? enquiry.source}
                    </Badge>
                  </TableCell>
                  <TableCell>{enquiry.course_interest_name || "—"}</TableCell>
                  <TableCell>
                    <StatusBadge status={enquiry.status} />
                  </TableCell>
                  <TableCell className="whitespace-nowrap text-muted-foreground">
                    {formatDate(enquiry.created_at)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          )}
        </Table>
      </div>
    </div>
  );
}

export default function EnquiriesPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF"]}>
      <EnquiriesContent />
    </RequireRole>
  );
}
