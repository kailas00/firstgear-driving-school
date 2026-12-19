"use client";

import { useState } from "react";
import { toast } from "sonner";
import { useMe } from "@/lib/auth";
import {
  useClaim,
  useConvert,
  useDuty,
  useReassign,
  useSetStatus,
} from "@/lib/crm";
import type { EnquiryDetail, EnquiryStatus, LostReason } from "@/lib/types";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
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

const LOST_REASONS: readonly { value: LostReason; label: string }[] = [
  { value: "PRICE", label: "Price" },
  { value: "TIMING", label: "Timing" },
  { value: "DISTANCE", label: "Distance" },
  { value: "OTHER_SCHOOL", label: "Chose another school" },
  { value: "NOT_ELIGIBLE", label: "Not eligible" },
  { value: "NO_RESPONSE", label: "No response" },
  { value: "OTHER", label: "Other" },
];

const LOST_LABELS = Object.fromEntries(
  LOST_REASONS.map((r) => [r.value, r.label])
);

const CONVERTIBLE = new Set<EnquiryStatus>([
  "CONTACTED",
  "TRIAL_BOOKED",
  "TRIAL_DONE",
]);

export function StatusActions({ enquiry }: { enquiry: EnquiryDetail }) {
  const { data: me } = useMe();
  const dutyQuery = useDuty();
  const setStatus = useSetStatus(enquiry.id);
  const claim = useClaim();
  const reassign = useReassign(enquiry.id);
  const convert = useConvert(enquiry.id);

  const [lostOpen, setLostOpen] = useState(false);
  const [lostReason, setLostReason] = useState<LostReason>("PRICE");
  const [lostNote, setLostNote] = useState("");

  const canClaim = !enquiry.assigned_to || enquiry.is_overdue;
  const canConvert =
    CONVERTIBLE.has(enquiry.status) && !enquiry.converted_learner;
  const isOwner = me?.role === "OWNER";
  const staffOptions = dutyQuery.data?.staff ?? [];

  function handleStatus(next: EnquiryStatus) {
    setStatus.mutate(
      { status: next },
      {
        onSuccess: () => toast.success(`Status updated to ${next.replace(/_/g, " ")}`),
        onError: (err) => toast.error(err.message),
      }
    );
  }

  function handleMarkLost() {
    setStatus.mutate(
      { status: "LOST", lost_reason: lostReason, lost_note: lostNote.trim() },
      {
        onSuccess: () => {
          toast.success("Marked as lost");
          setLostOpen(false);
          setLostNote("");
        },
        onError: (err) => toast.error(err.message),
      }
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        {enquiry.allowed_next_statuses
          .filter((s) => s !== "LOST" && s !== "ENROLLED")
          .map((s) => (
            <Button
              key={s}
              variant="outline"
              size="sm"
              className="rounded-full"
              disabled={setStatus.isPending}
              onClick={() => handleStatus(s)}
            >
              Move to {s.replace(/_/g, " ")}
            </Button>
          ))}

        {enquiry.allowed_next_statuses.includes("LOST") && (
          <Button
            variant="outline"
            size="sm"
            className="rounded-full text-destructive hover:text-destructive"
            onClick={() => setLostOpen(true)}
          >
            Mark lost
          </Button>
        )}

        {canClaim && (
          <Button
            variant="secondary"
            size="sm"
            className="rounded-full"
            disabled={claim.isPending}
            onClick={() =>
              claim.mutate(enquiry.id, {
                onSuccess: () => toast.success("Enquiry assigned to you"),
                onError: (err) => toast.error(err.message),
              })
            }
          >
            {enquiry.is_overdue ? "Take over overdue" : "Claim"}
          </Button>
        )}

        {canConvert && (
          <Button
            size="sm"
            className="rounded-full bg-primary text-primary-foreground"
            disabled={convert.isPending}
            onClick={() =>
              convert.mutate(undefined, {
                onSuccess: () => toast.success("Converted to learner"),
                onError: (err) => toast.error(err.message),
              })
            }
          >
            {convert.isPending ? "Converting..." : "Convert to learner"}
          </Button>
        )}
      </div>

      {isOwner && staffOptions.length > 0 && (
        <div className="flex max-w-xs items-center gap-2">
          <Label htmlFor="reassign-select" className="shrink-0 text-xs text-muted-foreground">
            Assign to
          </Label>
          <Select
            value={enquiry.assigned_to ?? ""}
            items={Object.fromEntries(staffOptions.map((s) => [s.user_id, s.name]))}
            onValueChange={(userId) => {
              if (!userId || userId === enquiry.assigned_to) return;
              reassign.mutate(userId, {
                onSuccess: () => toast.success("Enquiry reassigned"),
                onError: (err) => toast.error(err.message),
              });
            }}
          >
            <SelectTrigger id="reassign-select" className="rounded-xl">
              <SelectValue placeholder="Choose staff" />
            </SelectTrigger>
            <SelectContent>
              {staffOptions.map((s) => (
                <SelectItem key={s.user_id} value={s.user_id}>
                  {s.name} {s.on_duty ? "(on duty)" : ""}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      )}

      <Dialog open={lostOpen} onOpenChange={setLostOpen}>
        <DialogContent className="rounded-3xl sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Mark enquiry lost</DialogTitle>
            <DialogDescription>
              Pick a reason so owner reports stay accurate. You can reopen to
              Contacted later if they return.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="lost-reason">Reason</Label>
              <Select
                value={lostReason}
                items={LOST_LABELS}
                onValueChange={(v) => {
                  if (v) setLostReason(v as LostReason);
                }}
              >
                <SelectTrigger id="lost-reason" className="w-full rounded-xl">
                  <SelectValue placeholder="Select reason" />
                </SelectTrigger>
                <SelectContent>
                  {LOST_REASONS.map((r) => (
                    <SelectItem key={r.value} value={r.value}>
                      {r.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="lost-note">Note (optional)</Label>
              <Input
                id="lost-note"
                value={lostNote}
                onChange={(e) => setLostNote(e.target.value)}
                placeholder="Any extra context"
                className="rounded-xl"
              />
            </div>
          </div>
          <DialogFooter>
            <Button
              variant="outline"
              className="rounded-full"
              onClick={() => setLostOpen(false)}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              className="rounded-full"
              disabled={setStatus.isPending}
              onClick={handleMarkLost}
            >
              Mark lost
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
