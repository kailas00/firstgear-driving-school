"use client";

import Link from "next/link";
import { ArrowRight, MessageCircle, Phone } from "lucide-react";
import type { Enquiry } from "@/lib/types";
import { cn } from "@/lib/utils";
import { sourceLabel, statusLabel } from "@/lib/labels";

function relativeTime(iso: string): string {
  const diffMs = Date.now() - new Date(iso).getTime();
  if (Number.isNaN(diffMs)) return "";
  const mins = Math.max(0, Math.floor(diffMs / 60000));
  if (mins < 60) return `${mins} min ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs} h ago`;
  const days = Math.floor(hrs / 24);
  return days === 1 ? "yesterday" : `${days} days ago`;
}

/** What the person told us they want, in one plain line. */
function wants(e: Enquiry): string {
  const parts = [e.course_interest_name || "Not sure which course yet"];
  if (e.preferred_time) parts.push(`prefers ${e.preferred_time.toLowerCase()}`);
  if (e.has_learner_licence) parts.push("has a learner's licence");
  if (e.for_whom === "CHILD" && e.learner_name)
    parts.push(`for ${e.learner_name}`);
  return parts.join(" · ");
}

/** The single thing staff should do next with this person. */
function nextStep(e: Enquiry): string {
  switch (e.status) {
    case "NEW":
      return "Call them back";
    case "CONTACTED":
      return "Offer a free trial";
    case "TRIAL_REQUESTED":
      return "Book their trial";
    case "TRIAL_BOOKED":
      return "Trial coming up";
    case "TRIAL_DONE":
      return "Make them a learner";
    case "ENROLLED":
      return "Joined";
    default:
      return "Open";
  }
}

export function EnquiryRow({ enquiry }: { enquiry: Enquiry }) {
  const waiting = enquiry.status === "NEW";
  const closed = enquiry.status === "ENROLLED" || enquiry.status === "LOST";
  const digits = enquiry.phone.replace(/\D/g, "");

  return (
    <div
      className={cn(
        "flex flex-col gap-3 rounded-2xl border bg-card px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between",
        enquiry.is_overdue && "border-destructive/50 bg-destructive/[0.03]",
      )}
    >
      <Link
        href={`/crm/${enquiry.id}`}
        className="group min-w-0 flex-1 space-y-1"
      >
        <div className="flex flex-wrap items-center gap-2">
          <span className="truncate font-medium group-hover:underline">
            {enquiry.name}
          </span>
          {enquiry.is_overdue ? (
            <span className="rounded-full bg-destructive px-2.5 py-0.5 text-[11px] font-semibold text-white">
              Late reply
            </span>
          ) : waiting ? (
            <span className="rounded-full bg-accent px-2.5 py-0.5 text-[11px] font-semibold text-accent-foreground">
              Needs a reply
            </span>
          ) : (
            <span className="rounded-full bg-muted px-2.5 py-0.5 text-[11px] text-muted-foreground">
              {statusLabel(enquiry.status)}
            </span>
          )}
        </div>
        <p className="text-sm">
          <span className="text-muted-foreground">Wants: </span>
          {wants(enquiry)}
        </p>
        {enquiry.notes && (
          <p className="line-clamp-1 text-xs italic text-muted-foreground">
            “{enquiry.notes}”
          </p>
        )}
        <p className="text-xs text-muted-foreground">
          {sourceLabel(enquiry.source)} · {relativeTime(enquiry.created_at)} ·{" "}
          {enquiry.assigned_to_name
            ? `with ${enquiry.assigned_to_name}`
            : "no one has taken it yet"}
        </p>
      </Link>

      <div className="flex flex-wrap items-center justify-end gap-2">
        {!closed && digits && (
          <>
            <a
              href={`tel:+${digits}`}
              className="inline-flex h-8 items-center gap-1.5 rounded-full border bg-background px-3 text-xs font-medium hover:bg-muted"
              aria-label={`Call ${enquiry.name}`}
            >
              <Phone className="size-3.5" /> Call
            </a>
            <a
              href={`https://wa.me/${digits}`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex h-8 items-center gap-1.5 rounded-full border bg-background px-3 text-xs font-medium hover:bg-muted"
              aria-label={`WhatsApp ${enquiry.name}`}
            >
              <MessageCircle className="size-3.5" /> WhatsApp
            </a>
          </>
        )}
        <Link
          href={`/crm/${enquiry.id}`}
          className={cn(
            "inline-flex h-8 items-center gap-1.5 rounded-full px-3.5 text-xs font-semibold",
            closed
              ? "border text-muted-foreground hover:bg-muted"
              : "bg-primary text-primary-foreground hover:opacity-90",
          )}
        >
          {nextStep(enquiry)} <ArrowRight className="size-3.5" />
        </Link>
      </div>
    </div>
  );
}
