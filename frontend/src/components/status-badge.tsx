"use client";

import { Badge } from "@/components/ui/badge";
import { useT } from "@/lib/i18n";

/** Plain words for the codes the server uses. */
const PLAIN: Record<string, string> = {
  ISSUED: "Not paid",
  PARTIALLY_PAID: "Part paid",
  PAID: "Paid",
  DRAFT: "Draft",
  VOID: "Cancelled",
  SCHEDULED: "Booked",
  LATE_CANCELLED: "Cancelled late",
  CANCELLED: "Cancelled",
  COMPLETED: "Done",
  NO_SHOW: "Missed",
  NEW: "New",
  CONTACTED: "Contacted",
  TRIAL_REQUESTED: "Wants a trial",
  TRIAL_BOOKED: "Trial booked",
  TRIAL_DONE: "Trial done",
  CONVERTED: "Joined",
  LOST: "Not interested",
  OUT_OF_SERVICE: "Not in use",
  BREAKDOWN: "Broken down",
  AVAILABLE: "Ready",
};

export function plainStatus(status: string): string {
  const s = status.toUpperCase();
  if (PLAIN[s]) return PLAIN[s];
  const words = s.replace(/_/g, " ").toLowerCase();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

const DEFAULT_STATUS_SET = new Set([
  "ACTIVE",
  "AVAILABLE",
  "ENROLLED",
  "CONVERTED",
  "COMPLETED",
  "OK",
]);

const DESTRUCTIVE_STATUS_SET = new Set([
  "INACTIVE",
  "LOST",
  "CANCELLED",
  "OUT_OF_SERVICE",
  "BREAKDOWN",
]);

export function StatusBadge({ status }: { status: string }) {
  const normalized = status.toUpperCase();
  const variant = DEFAULT_STATUS_SET.has(normalized)
    ? "default"
    : DESTRUCTIVE_STATUS_SET.has(normalized)
      ? "destructive"
      : "secondary";

  const t = useT();
  return <Badge variant={variant}>{t(plainStatus(normalized))}</Badge>;
}

export function ActiveBadge({ isActive }: { isActive: boolean }) {
  return (
    <Badge variant={isActive ? "default" : "outline"}>
      {isActive ? "Active" : "Inactive"}
    </Badge>
  );
}
