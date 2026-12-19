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
import { ENQUIRY_ACTION, ENQUIRY_ORDER, lostReasonLabel, statusLabel } from "@/lib/labels";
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

const LOST_REASONS: readonly { value: LostReason; label: string }[] = (
  ["PRICE", "TIMING", "DISTANCE", "OTHER_SCHOOL", "NOT_ELIGIBLE", "NO_RESPONSE", "OTHER"] as LostReason[]
).map((value) => ({ value, label: lostReasonLabel(value) }));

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

  // The one usual next step goes first as the main button; anything else is a quieter option.
  const moves = enquiry.allowed_next_statuses.filter((s) => s !== "LOST" && s !== "ENROLLED");
  const currentIndex = ENQUIRY_ORDER.indexOf(enquiry.status);
  const mainMove = moves.find((s) => ENQUIRY_ORDER.indexOf(s) === currentIndex + 1) ?? null;
  const otherMoves = moves.filter((s) => s !== mainMove);

  function handleStatus(next: EnquiryStatus) {
    setStatus.mutate(
      { status: next },
      {
        onSuccess: () => toast.success(`Saved: ${statusLabel(next)}`),
        onError: (err) => toast.error(err.message),
      }
    );
  }

  function handleMarkLost() {
    setStatus.mutate(
      { status: "LOST", lost_reason: lostReason, lost_note: lostNote.trim() },
      {
        onSuccess: () => {
          toast.success("Saved: not interested");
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
        {canConvert && (
          <Button
            size="sm"
            className="rounded-full bg-primary text-primary-foreground"
            disabled={convert.isPending}
            onClick={() =>
              convert.mutate(undefined, {
                onSuccess: () => toast.success("Done. They are now a learner."),
                onError: (err) => toast.error(err.message),
              })
            }
          >
            {convert.isPending ? "Saving..." : "Make them a learner"}
          </Button>
        )}

        {mainMove && (
          <Button
            size="sm"
            variant={canConvert ? "outline" : "default"}
            className="rounded-full"
            disabled={setStatus.isPending}
            onClick={() => handleStatus(mainMove)}
          >
            {ENQUIRY_ACTION[mainMove] ?? statusLabel(mainMove)}
          </Button>
        )}

        {otherMoves.map((s) => (
          <Button
            key={s}
            variant="ghost"
            size="sm"
            className="rounded-full text-muted-foreground"
            disabled={setStatus.isPending}
            onClick={() => handleStatus(s)}
          >
            {ENQUIRY_ACTION[s] ?? statusLabel(s)}
          </Button>
        ))}

        {enquiry.allowed_next_statuses.includes("LOST") && (
          <Button
            variant="outline"
            size="sm"
            className="rounded-full text-destructive hover:text-destructive"
            onClick={() => setLostOpen(true)}
          >
            Not interested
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
                onSuccess: () => toast.success("This one is yours now"),
                onError: (err) => toast.error(err.message),
              })
            }
          >
            {enquiry.is_overdue ? "Take over (late reply)" : "Take this one"}
          </Button>
        )}

      </div>

      {isOwner && staffOptions.length > 0 && (
        <div className="flex max-w-xs items-center gap-2">
          <Label htmlFor="reassign-select" className="shrink-0 text-xs text-muted-foreground">
            Handled by
          </Label>
          <Select
            value={enquiry.assigned_to ?? ""}
            items={Object.fromEntries(staffOptions.map((s) => [s.user_id, s.name]))}
            onValueChange={(userId) => {
              if (!userId || userId === enquiry.assigned_to) return;
              reassign.mutate(userId, {
                onSuccess: () => toast.success("Handed over"),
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
            <DialogTitle>Not interested?</DialogTitle>
            <DialogDescription>
              Pick the main reason. If they come back later, you can open it again.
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
              Save
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
