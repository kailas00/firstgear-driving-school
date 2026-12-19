"use client";

import { lostReasonLabel, sourceLabel, statusLabel } from "@/lib/labels";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { toast } from "sonner";
import { RequireRole } from "@/lib/auth";
import { useEnquiry, useUpdateEnquiry } from "@/lib/crm";
import type { EnquiryTag } from "@/lib/types";
import { FollowUpsPanel } from "@/components/crm/followups";
import { StatusActions } from "@/components/crm/status-actions";
import { Timeline } from "@/components/crm/timeline";
import { TrialPanel } from "@/components/crm/trial-panel";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

const ALL_TAGS: readonly { value: EnquiryTag; label: string }[] = [
  { value: "FIRST_TIMER", label: "First-timer" },
  { value: "NERVOUS", label: "Nervous" },
  { value: "FEMALE_INSTRUCTOR", label: "Female instructor" },
  { value: "EARLY_MORNING", label: "Early morning" },
  { value: "WEEKEND_ONLY", label: "Weekend only" },
  { value: "LICENCE_HOLDER", label: "Licence holder" },
  { value: "NEEDS_PICKUP", label: "Needs pickup" },
  { value: "AGE_PENDING", label: "Age pending" },
];

function EnquiryDetailContent() {
  const params = useParams<{ id: string }>();
  const id = params?.id ?? "";
  const enquiryQuery = useEnquiry(id);
  const updateMutation = useUpdateEnquiry(id);

  if (enquiryQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-40" />
        <Skeleton className="h-44 w-full rounded-3xl" />
        <Skeleton className="h-64 w-full rounded-3xl" />
      </div>
    );
  }

  if (enquiryQuery.isError || !enquiryQuery.data) {
    return (
      <div className="space-y-3">
        <Link
          href="/crm"
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          Back to inbox
        </Link>
        <p className="rounded-3xl border bg-card p-6 text-sm text-destructive">
          {enquiryQuery.error?.message ?? "Enquiry not found."}
        </p>
      </div>
    );
  }

  const enquiry = enquiryQuery.data;

  function toggleTag(tag: EnquiryTag) {
    const current = enquiry.tags ?? [];
    const next = current.includes(tag)
      ? current.filter((t) => t !== tag)
      : [...current, tag];
    updateMutation.mutate(
      { tags: next },
      {
        onSuccess: () => toast.success("Tags updated"),
        onError: (err) => toast.error(err.message),
      }
    );
  }

  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <Link
          href="/crm"
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          Back to inbox
        </Link>

        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-3xl font-semibold tracking-tight">
                {enquiry.name}
              </h1>
              {enquiry.is_overdue && (
                <Badge variant="destructive" className="rounded-full">
                  Late reply
                </Badge>
              )}
              {enquiry.status === "NEW" && !enquiry.is_overdue ? (
                <span className="rounded-full bg-accent px-3 py-0.5 text-xs font-semibold text-accent-foreground">
                  Needs a reply
                </span>
              ) : (
                <Badge variant="secondary" className="rounded-full">
                  {statusLabel(enquiry.status)}
                </Badge>
              )}
            </div>
            <p className="text-sm text-muted-foreground">
              {enquiry.phone} · {sourceLabel(enquiry.source)}
              {enquiry.source_detail ? ` (${enquiry.source_detail})` : ""} ·{" "}
              {enquiry.course_interest_name || "No course selected"} · Handled by{" "}
              {enquiry.assigned_to_name || "no one yet"}
            </p>
          </div>
        </div>
      </div>

      <Card className="rounded-3xl">
        <CardContent className="space-y-4 pt-6">
          <StatusActions enquiry={enquiry} />

          <div className="flex flex-wrap gap-1.5">
            {ALL_TAGS.map((tag) => {
              const active = (enquiry.tags ?? []).includes(tag.value);
              return (
                <button
                  key={tag.value}
                  type="button"
                  disabled={updateMutation.isPending}
                  onClick={() => toggleTag(tag.value)}
                  className={cn(
                    "rounded-full border px-3 py-1 text-xs font-medium transition-colors",
                    active
                      ? "border-primary bg-primary text-primary-foreground"
                      : "border-border bg-background text-muted-foreground hover:text-foreground"
                  )}
                >
                  {tag.label}
                </button>
              );
            })}
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card className="rounded-3xl">
            <CardHeader>
              <CardTitle className="text-lg">Timeline</CardTitle>
            </CardHeader>
            <CardContent>
              <Timeline enquiryId={enquiry.id} activities={enquiry.activities} />
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card className="rounded-3xl">
            <CardHeader>
              <CardTitle className="text-lg">Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <div className="flex justify-between gap-2">
                <span className="text-muted-foreground">For whom</span>
                <span className="font-medium">
                  {enquiry.for_whom === "CHILD" ? "Child" : "Self"}
                </span>
              </div>
              {enquiry.for_whom === "CHILD" && (
                <div className="flex justify-between gap-2">
                  <span className="text-muted-foreground">Learner</span>
                  <span className="font-medium">{enquiry.learner_name || "—"}</span>
                </div>
              )}
              {enquiry.learner_date_of_birth && (
                <div className="flex justify-between gap-2">
                  <span className="text-muted-foreground">DOB</span>
                  <span className="font-medium">{enquiry.learner_date_of_birth}</span>
                </div>
              )}
              <div className="flex justify-between gap-2">
                <span className="text-muted-foreground">Preferred time</span>
                <span className="font-medium">{enquiry.preferred_time || "—"}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-muted-foreground">Pickup</span>
                <span className="text-right font-medium">
                  {enquiry.pickup_address || "—"}
                </span>
              </div>
              {enquiry.lost_reason && (
                <div className="rounded-xl bg-destructive/10 p-2.5 text-destructive">
                  Reason: {lostReasonLabel(enquiry.lost_reason)}
                  {enquiry.lost_note ? ` — ${enquiry.lost_note}` : ""}
                </div>
              )}
              {enquiry.notes && (
                <p className="rounded-xl bg-muted/60 p-2.5 text-muted-foreground">
                  {enquiry.notes}
                </p>
              )}
            </CardContent>
          </Card>

          <Card className="rounded-3xl">
            <CardHeader>
              <CardTitle className="text-lg">Trial</CardTitle>
            </CardHeader>
            <CardContent>
              <TrialPanel enquiry={enquiry} />
            </CardContent>
          </Card>

          <Card className="rounded-3xl">
            <CardHeader>
              <CardTitle className="text-lg">Follow-ups</CardTitle>
            </CardHeader>
            <CardContent>
              <FollowUpsPanel
                enquiryId={enquiry.id}
                followups={enquiry.followups}
              />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default function EnquiryDetailPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF"]}>
      <EnquiryDetailContent />
    </RequireRole>
  );
}
