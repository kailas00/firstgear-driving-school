"use client";

import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import type { Enquiry } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

const SOURCE_LABELS: Record<string, string> = {
  CALL: "Call",
  MISSED_CALL: "Missed call",
  WALK_IN: "Walk-in",
  WHATSAPP: "WhatsApp",
  WEBSITE: "Website",
  GOOGLE: "Google",
  REFERRAL: "Referral",
};

function relativeTime(iso: string): string {
  const diffMs = Date.now() - new Date(iso).getTime();
  if (Number.isNaN(diffMs)) return "";
  const mins = Math.max(0, Math.floor(diffMs / 60000));
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  return `${days}d ago`;
}

export function EnquiryRow({ enquiry }: { enquiry: Enquiry }) {
  const isWaiting = enquiry.status === "NEW";

  return (
    <Link
      href={`/crm/${enquiry.id}`}
      className={cn(
        "group flex flex-col gap-3 rounded-2xl border bg-card px-4 py-3.5 transition-colors hover:border-foreground/25 sm:flex-row sm:items-center sm:justify-between",
        enquiry.is_overdue && "border-destructive/50 bg-destructive/[0.03]"
      )}
    >
      <div className="min-w-0 flex-1 space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="truncate font-medium text-foreground">
            {enquiry.name}
          </span>
          <span className="text-xs text-muted-foreground tabular-nums">
            {enquiry.phone}
          </span>
          {enquiry.is_overdue && (
            <Badge variant="destructive" className="rounded-full text-[11px]">
              Overdue
            </Badge>
          )}
          {isWaiting && !enquiry.is_overdue && (
            <span className="inline-flex items-center rounded-full bg-accent px-2.5 py-0.5 text-[11px] font-semibold text-accent-foreground">
              Waiting
            </span>
          )}
          {!isWaiting && (
            <Badge variant="secondary" className="rounded-full text-[11px]">
              {enquiry.status.replace(/_/g, " ")}
            </Badge>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
          <span>{SOURCE_LABELS[enquiry.source] ?? enquiry.source}</span>
          <span>·</span>
          <span>{enquiry.course_interest_name || "No course selected"}</span>
          <span>·</span>
          <span>{enquiry.assigned_to_name || "Unassigned"}</span>
          <span>·</span>
          <span className="tabular-nums">{relativeTime(enquiry.created_at)}</span>
        </div>
      </div>

      <div className="flex items-center justify-end gap-2">
        {enquiry.tags.slice(0, 2).map((tag) => (
          <span
            key={tag}
            className="hidden rounded-full bg-muted px-2 py-0.5 text-[11px] text-muted-foreground lg:inline-flex"
          >
            {tag.replace(/_/g, " ").toLowerCase()}
          </span>
        ))}
        <span className="inline-flex size-8 items-center justify-center rounded-full border border-border bg-background text-foreground transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
          <ArrowUpRight className="size-4" />
        </span>
      </div>
    </Link>
  );
}
