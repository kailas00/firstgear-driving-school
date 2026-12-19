"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

interface DeadlineItem {
  id: string;
  learner_name: string;
  stage: string;
  ll_number: string;
  ll_issued_on: string | null;
  test_eligible_from: string | null;
  ll_expires_on: string | null;
  days_left: number | null;
}

type DeadlinesResponse = Record<
  "WAITING" | "ELIGIBLE" | "EXPIRING_SOON" | "EXPIRED",
  DeadlineItem[]
>;

const COLUMNS: readonly {
  key: keyof DeadlinesResponse;
  title: string;
  accent?: string;
}[] = [
  { key: "WAITING", title: "Waiting (30d)" },
  { key: "ELIGIBLE", title: "Eligible" },
  { key: "EXPIRING_SOON", title: "Expiring soon", accent: "bg-accent text-accent-foreground" },
  { key: "EXPIRED", title: "Expired", accent: "bg-destructive/15 text-destructive" },
];

function LicencesContent() {
  const query = useQuery<DeadlinesResponse, ApiError>({
    queryKey: ["licensing-deadlines"],
    queryFn: () => apiFetch<DeadlinesResponse>("/api/licensing/deadlines"),
  });

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand-olive">
          RTO compliance
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">
          Licence deadlines
        </h1>
        <p className="text-sm text-muted-foreground">
          Driving tests open 30 days after Learner&apos;s Licence issue and
          expire at 6 months.
        </p>
      </div>

      {query.isLoading ? (
        <Skeleton className="h-64 w-full rounded-3xl" />
      ) : query.isError || !query.data ? (
        <p className="rounded-3xl border border-destructive/30 bg-card p-6 text-sm text-destructive">
          {query.error?.message ?? "Could not load licence deadlines."}
        </p>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {COLUMNS.map((col) => {
            const items = query.data[col.key] ?? [];
            return (
              <Card key={col.key} className="rounded-3xl">
                <CardHeader className="flex flex-row items-center justify-between pb-3">
                  <CardTitle className="text-base">{col.title}</CardTitle>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-semibold tabular-nums ${
                      col.accent ?? "bg-muted text-muted-foreground"
                    }`}
                  >
                    {items.length}
                  </span>
                </CardHeader>
                <CardContent className="space-y-2.5">
                  {items.length === 0 ? (
                    <p className="text-xs text-muted-foreground">None</p>
                  ) : (
                    items.map((item) => (
                      <div
                        key={item.id}
                        className="space-y-1 rounded-2xl border bg-background p-3 text-sm"
                      >
                        <p className="font-medium">{item.learner_name}</p>
                        {item.ll_number && (
                          <p className="text-xs text-muted-foreground">
                            {item.ll_number}
                          </p>
                        )}
                        <div className="flex flex-wrap items-center gap-1.5 pt-1">
                          {item.days_left !== null && (
                            <Badge variant="outline" className="rounded-full text-[11px] tabular-nums">
                              {item.days_left < 0
                                ? `${Math.abs(item.days_left)}d overdue`
                                : `${item.days_left}d left`}
                            </Badge>
                          )}
                          {item.test_eligible_from && col.key === "WAITING" && (
                            <span className="text-[11px] text-muted-foreground">
                              Test from {item.test_eligible_from}
                            </span>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function LicencesPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "LEARNER", "PARENT"]}>
      <LicencesContent />
    </RequireRole>
  );
}
