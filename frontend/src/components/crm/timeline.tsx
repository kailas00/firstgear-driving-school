"use client";

import { lostReasonLabel, sourceLabel, statusLabel } from "@/lib/labels";
import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import { useLogActivity } from "@/lib/crm";
import type { Activity, ActivityKind } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

const LOGGABLE_KINDS: readonly { value: ActivityKind; label: string }[] = [
  { value: "CALL_OUT", label: "Call out" },
  { value: "CALL_IN", label: "Call in" },
  { value: "MISSED_CALL", label: "Missed call" },
  { value: "WHATSAPP_OUT", label: "WhatsApp out" },
  { value: "WHATSAPP_IN", label: "WhatsApp in" },
  { value: "VISIT", label: "Visit" },
  { value: "NOTE", label: "Note" },
];

const KIND_LABELS: Record<string, string> = {
  CALL_OUT: "Call out",
  CALL_IN: "Call in",
  MISSED_CALL: "Missed call",
  WHATSAPP_OUT: "WhatsApp out",
  WHATSAPP_IN: "WhatsApp in",
  VISIT: "Visit",
  NOTE: "Note",
  STATUS_CHANGE: "Status",
  ASSIGNMENT: "Assigned",
  TRIAL_EVENT: "Trial",
};

function formatDateTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(d);
}

/** Server notes use codes ("Status changed from NEW to CONTACTED"); show them in plain words. */
function plainSummary(text: string): string {
  return text
    .replace(/Status changed from ([A-Z_]+) to ([A-Z_]+)/, (_, a: string, b: string) => `Moved from "${statusLabel(a)}" to "${statusLabel(b)}"`)
    .replace(/\(([A-Z_]{3,})\)$/, (_, r: string) => `(${lostReasonLabel(r)})`)
    .replace(/via ([A-Z_]{3,})/, (_, src: string) => `via ${sourceLabel(src).toLowerCase()}`);
}

export function Timeline({
  enquiryId,
  activities,
}: {
  enquiryId: string;
  activities: Activity[];
}) {
  const [kind, setKind] = useState<ActivityKind>("CALL_OUT");
  const [summary, setSummary] = useState("");
  const logMutation = useLogActivity(enquiryId);

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!summary.trim()) return;
    logMutation.mutate(
      { kind, summary: summary.trim() },
      {
        onSuccess: () => {
          setSummary("");
          toast.success("Activity logged");
        },
        onError: (err) => toast.error(err.message),
      }
    );
  }

  return (
    <div className="space-y-4">
      <form
        onSubmit={handleSubmit}
        className="flex flex-col gap-2 rounded-2xl border bg-muted/40 p-3 sm:flex-row"
      >
        <Select
          value={kind}
          items={KIND_LABELS}
          onValueChange={(v) => {
            if (v) setKind(v as ActivityKind);
          }}
        >
          <SelectTrigger className="w-full rounded-xl bg-card sm:w-40">
            <SelectValue placeholder="Type" />
          </SelectTrigger>
          <SelectContent>
            {LOGGABLE_KINDS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Input
          placeholder="What happened? (e.g. Explained Car + Licence, prefers 7 AM)"
          value={summary}
          onChange={(e) => setSummary(e.target.value)}
          disabled={logMutation.isPending}
          className="flex-1 rounded-xl bg-card"
        />
        <Button
          type="submit"
          className="rounded-full"
          disabled={logMutation.isPending || !summary.trim()}
        >
          Log
        </Button>
      </form>

      {activities.length === 0 ? (
        <p className="py-4 text-sm text-muted-foreground">No activity yet.</p>
      ) : (
        <ol className="space-y-2.5">
          {activities.map((item) => (
            <li
              key={item.id}
              className="flex items-start gap-3 rounded-2xl border bg-card px-4 py-3 text-sm"
            >
              <span className="mt-0.5 shrink-0 rounded-full bg-muted px-2.5 py-0.5 text-[11px] font-medium text-foreground">
                {KIND_LABELS[item.kind] ?? item.kind}
              </span>
              <div className="min-w-0 flex-1 space-y-0.5">
                <p className="text-foreground">{plainSummary(item.summary)}</p>
                <p className="text-xs text-muted-foreground">
                  {item.actor_name || "System"} · {formatDateTime(item.created_at)}
                </p>
              </div>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
