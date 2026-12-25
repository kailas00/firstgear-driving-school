"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Check } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import { StatusBadge } from "@/components/status-badge";
import { Skeleton } from "@/components/ui/skeleton";

interface Home {
  todo: { key: string; count: number }[];
  lessons: {
    id: string;
    start: string;
    status: string;
    who: string;
    instructor: string;
    vehicle: string;
    trial: boolean;
  }[];
}

const TODO: Record<string, [text: string, href: string]> = {
  needs_new_time: ["Lessons need a new time", "/schedule"],
  breakdowns: ["Cars broken down", "/vehicles"],
  time_off: ["Leave requests to answer", "/time-off"],
  refunds: ["Payments to refund this week", "/audit"],
  enquiries: ["People waiting for a reply", "/crm"],
  trials: ["Free trials to confirm", "/crm"],
  documents: ["Documents to check", "/documents"],
  car_alerts: ["Car papers or service due", "/vehicles"],
};

/** The office starts here: what needs doing, then today's lessons. */
export function OfficeHome() {
  const { data, isLoading, error } = useQuery<Home, ApiError>({
    queryKey: ["office-home"],
    queryFn: () => apiFetch<Home>("/api/home"),
    refetchInterval: 60_000,
  });
  if (isLoading) return <Skeleton className="h-64 w-full rounded-3xl" />;
  if (!data) return <p className="text-sm text-destructive">{error?.message}</p>;
  return (
    <div className="grid items-start gap-6 lg:grid-cols-2">
      <section className="space-y-3">
        <h2 className="text-lg font-semibold">Needs doing</h2>
        {data.todo.length === 0 ? (
          <p className="flex items-center gap-2 rounded-3xl border bg-card p-5 text-sm">
            <Check className="size-4 text-brand-olive" /> All caught up.
          </p>
        ) : (
          <ul className="divide-y overflow-hidden rounded-3xl border bg-card">
            {data.todo.map(({ key, count }) => (
              <li key={key}>
                <Link href={TODO[key]?.[1] ?? "/dashboard"} className="flex items-center gap-4 px-5 py-3.5 text-sm font-medium hover:bg-muted">
                  <span className="min-w-8 text-xl font-semibold tabular-nums">{count}</span>
                  <span className="flex-1">{TODO[key]?.[0] ?? key}</span>
                  <ArrowRight className="size-4 text-muted-foreground" />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
      <section className="space-y-3">
        <h2 className="text-lg font-semibold">Lessons today</h2>
        {data.lessons.length === 0 ? (
          <p className="rounded-3xl border bg-card p-5 text-sm text-muted-foreground">No lessons today.</p>
        ) : (
          <ul className="divide-y rounded-3xl border bg-card">
            {data.lessons.map((l) => (
              <li key={l.id} className="flex items-center gap-4 px-5 py-3 text-sm">
                <span className="w-18 shrink-0 font-semibold tabular-nums">
                  {new Date(l.start).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" })}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-medium">{l.who}{l.trial && " (free trial)"}</span>
                  <span className="block truncate text-xs text-muted-foreground">{l.instructor} · {l.vehicle}</span>
                </span>
                <StatusBadge status={l.status} />
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
