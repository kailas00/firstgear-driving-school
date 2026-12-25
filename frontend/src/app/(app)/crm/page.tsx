"use client";

import { codeLabel } from "@/lib/labels";
import { useState } from "react";
import Link from "next/link";
import { CheckCircle2 } from "lucide-react";
import { toast } from "sonner";
import { RequireRole } from "@/lib/auth";
import {
  useEnquiries,
  useFollowUps,
  useMarkFollowUpDone,
  useTrialRequests,
} from "@/lib/crm";
import { DutyToggle } from "@/components/crm/duty-toggle";
import { EnquiryRow } from "@/components/crm/enquiry-row";
import { InboxTabs, type StaffInboxTab } from "@/components/crm/inbox-tabs";
import { QuickAddDialog } from "@/components/crm/quick-add";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

function CrmInboxContent() {
  const [tab, setTab] = useState<StaffInboxTab>("waiting");

  const waitingQuery = useEnquiries("waiting");
  const mineQuery = useEnquiries("mine");
  const allQuery = useEnquiries("all");
  const trialsQuery = useTrialRequests("REQUESTED");
  const followupsQuery = useFollowUps({ due: true });
  const doneFollowUp = useMarkFollowUpDone();

  const counts = {
    waiting: waitingQuery.data?.count,
    mine: mineQuery.data?.count,
    all: allQuery.data?.count,
    trials: trialsQuery.data?.count,
    followups: followupsQuery.data?.count,
  };

  const activeEnquiriesQuery =
    tab === "waiting" ? waitingQuery : tab === "mine" ? mineQuery : allQuery;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Enquiries</h1>
          <p className="text-sm text-muted-foreground">
            People who asked about lessons. Call or WhatsApp them, then press
            the black button for the next step.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <DutyToggle />
          <QuickAddDialog />
        </div>
      </div>

      <InboxTabs active={tab} onChange={setTab} counts={counts} />

      {tab === "trials" ? (
        <div className="space-y-2.5">
          {trialsQuery.isLoading ? (
            <Skeleton className="h-24 w-full rounded-2xl" />
          ) : (trialsQuery.data?.results ?? []).length === 0 ? (
            <p className="rounded-3xl border bg-card p-8 text-center text-sm text-muted-foreground">
              No pending trial requests.
            </p>
          ) : (
            (trialsQuery.data?.results ?? []).map((req) => (
              <Link
                key={req.id}
                href={`/crm/${req.enquiry}`}
                className="flex flex-col gap-2 rounded-2xl border bg-card px-4 py-3.5 transition-colors hover:border-foreground/25 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2">
                    <span className="font-medium">{req.enquiry_name}</span>
                    <span className="text-xs text-muted-foreground tabular-nums">
                      {req.enquiry_phone}
                    </span>
                    <span className="rounded-full bg-accent px-2.5 py-0.5 text-[11px] font-semibold text-accent-foreground">
                      {codeLabel(req.vehicle_type)}
                    </span>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Requested {req.date} at {req.start_time}
                  </p>
                </div>
                <Badge variant="secondary" className="w-fit rounded-full">
                  Open to confirm
                </Badge>
              </Link>
            ))
          )}
        </div>
      ) : tab === "followups" ? (
        <div className="space-y-2.5">
          {followupsQuery.isLoading ? (
            <Skeleton className="h-24 w-full rounded-2xl" />
          ) : (followupsQuery.data?.results ?? []).length === 0 ? (
            <p className="rounded-3xl border bg-card p-8 text-center text-sm text-muted-foreground">
              No follow-ups due right now.
            </p>
          ) : (
            (followupsQuery.data?.results ?? []).map((fu) => (
              <div
                key={fu.id}
                className="flex flex-col gap-3 rounded-2xl border border-destructive/30 bg-card px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between"
              >
                <Link
                  href={`/crm/${fu.enquiry}`}
                  className="min-w-0 flex-1 space-y-0.5"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-medium">{fu.enquiry_name}</span>
                    <span className="text-xs text-muted-foreground tabular-nums">
                      {fu.enquiry_phone}
                    </span>
                  </div>
                  <p className="text-sm text-foreground">
                    {fu.note || "Follow-up due"}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    Due {new Date(fu.due_at).toLocaleString("en-IN")} ·{" "}
                    {fu.assigned_to_name || "Unassigned"}
                  </p>
                </Link>
                <Button
                  size="sm"
                  variant="outline"
                  className="shrink-0 rounded-full"
                  disabled={doneFollowUp.isPending}
                  onClick={() =>
                    doneFollowUp.mutate(fu.id, {
                      onSuccess: () => toast.success("Follow-up marked done"),
                      onError: (err) => toast.error(err.message),
                    })
                  }
                >
                  <CheckCircle2 className="size-4" />
                  <span>Mark done</span>
                </Button>
              </div>
            ))
          )}
        </div>
      ) : (
        <div className="space-y-2.5">
          {activeEnquiriesQuery.isLoading ? (
            <>
              <Skeleton className="h-18 w-full rounded-2xl" />
              <Skeleton className="h-18 w-full rounded-2xl" />
              <Skeleton className="h-18 w-full rounded-2xl" />
            </>
          ) : activeEnquiriesQuery.isError ? (
            <div className="rounded-3xl border border-destructive/40 bg-card p-6 text-sm text-destructive">
              {activeEnquiriesQuery.error?.message ||
                "Failed to load enquiries."}
            </div>
          ) : (activeEnquiriesQuery.data?.results ?? []).length === 0 ? (
            <p className="rounded-3xl border bg-card p-8 text-center text-sm text-muted-foreground">
              No enquiries in this queue.
            </p>
          ) : (
            (activeEnquiriesQuery.data?.results ?? []).map((enquiry) => (
              <EnquiryRow key={enquiry.id} enquiry={enquiry} />
            ))
          )}
        </div>
      )}
    </div>
  );
}

export default function CrmInboxPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF"]}>
      <CrmInboxContent />
    </RequireRole>
  );
}
