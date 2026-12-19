"use client";

import { useState } from "react";
import { Download } from "lucide-react";
import { RequireRole } from "@/lib/auth";
import { useCrmSummary } from "@/lib/crm";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";

function isoDaysAgo(days: number): string {
  return new Date(Date.now() - days * 86400000).toISOString().slice(0, 10);
}

function CrmReportContent() {
  const [start, setStart] = useState(() => isoDaysAgo(29));
  const [end, setEnd] = useState(() => isoDaysAgo(0));
  const summaryQuery = useCrmSummary(start, end);
  const summary = summaryQuery.data;

  const exportUrl = `/api/crm/reports/enquiries.csv?start=${encodeURIComponent(
    start
  )}&end=${encodeURIComponent(end)}`;

  const maxSource = Math.max(
    1,
    ...(summary?.by_source.map((r) => r.enquiries) ?? [1])
  );
  const maxStaff = Math.max(
    1,
    ...(summary?.by_staff.map((r) => r.assigned) ?? [1])
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand-olive">
            Owner analytics
          </p>
          <h1 className="text-3xl font-semibold tracking-tight">CRM report</h1>
        </div>

        <div className="flex flex-wrap items-end gap-3">
          <div className="space-y-1">
            <Label htmlFor="rep-start" className="text-xs">
              From
            </Label>
            <Input
              id="rep-start"
              type="date"
              value={start}
              onChange={(e) => setStart(e.target.value)}
              className="rounded-xl bg-card"
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="rep-end" className="text-xs">
              To
            </Label>
            <Input
              id="rep-end"
              type="date"
              value={end}
              onChange={(e) => setEnd(e.target.value)}
              className="rounded-xl bg-card"
            />
          </div>
          <a
            href={exportUrl}
            className="inline-flex h-10 items-center gap-2 rounded-full bg-primary px-5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            <Download className="size-4" />
            <span>Export CSV</span>
          </a>
        </div>
      </div>

      {summaryQuery.isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2">
          <Skeleton className="h-28 rounded-3xl" />
          <Skeleton className="h-28 rounded-3xl" />
        </div>
      ) : summaryQuery.isError || !summary ? (
        <p className="rounded-3xl border border-destructive/30 bg-card p-6 text-sm text-destructive">
          {summaryQuery.error?.message ?? "Failed to load report."}
        </p>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <Card className="rounded-3xl">
              <CardContent className="pt-6">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Total enquiries
                </p>
                <p className="mt-2 text-4xl font-semibold tabular-nums">
                  {summary.total_enquiries}
                </p>
              </CardContent>
            </Card>
            <Card className="rounded-3xl">
              <CardContent className="pt-6">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Avg first response
                </p>
                <p className="mt-2 text-4xl font-semibold tabular-nums">
                  {summary.avg_first_response_minutes !== null
                    ? `${summary.avg_first_response_minutes}m`
                    : "—"}
                </p>
                <p className="text-xs text-muted-foreground">
                  Working minutes (06:00–20:00 IST)
                </p>
              </CardContent>
            </Card>
            <Card className="rounded-3xl">
              <CardContent className="pt-6">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Enrolled
                </p>
                <p className="mt-2 text-4xl font-semibold tabular-nums">
                  {summary.by_source.reduce((sum, r) => sum + r.enrolled, 0)}
                </p>
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="rounded-3xl">
              <CardHeader>
                <CardTitle className="text-lg">Conversion by source</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {summary.by_source.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No data in range.</p>
                ) : (
                  summary.by_source.map((row) => (
                    <div key={row.source} className="space-y-1.5">
                      <div className="flex items-center justify-between text-sm">
                        <span className="font-medium">
                          {row.source.replace(/_/g, " ")}
                        </span>
                        <span className="text-xs text-muted-foreground tabular-nums">
                          {row.enrolled}/{row.enquiries} ({row.conversion_pct}%)
                        </span>
                      </div>
                      <div className="h-2.5 w-full overflow-hidden rounded-full bg-muted">
                        <div
                          className="h-full rounded-full bg-primary"
                          style={{
                            width: `${Math.round((row.enquiries / maxSource) * 100)}%`,
                          }}
                        />
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card className="rounded-3xl">
              <CardHeader>
                <CardTitle className="text-lg">Conversion by staff</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {summary.by_staff.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No data in range.</p>
                ) : (
                  summary.by_staff.map((row) => (
                    <div key={row.user_id} className="space-y-1.5">
                      <div className="flex items-center justify-between text-sm">
                        <span className="font-medium">{row.name}</span>
                        <span className="text-xs text-muted-foreground tabular-nums">
                          {row.enrolled}/{row.assigned} ({row.conversion_pct}%)
                        </span>
                      </div>
                      <div className="h-2.5 w-full overflow-hidden rounded-full bg-muted">
                        <div
                          className="h-full rounded-full bg-brand-olive"
                          style={{
                            width: `${Math.round((row.assigned / maxStaff) * 100)}%`,
                          }}
                        />
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          <Card className="rounded-3xl">
            <CardHeader>
              <CardTitle className="text-lg">Lost reasons</CardTitle>
            </CardHeader>
            <CardContent>
              {summary.lost_reasons.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No lost enquiries in this date range.
                </p>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {summary.lost_reasons.map((item) => (
                    <div
                      key={item.reason}
                      className="inline-flex items-center gap-2 rounded-full border bg-background px-4 py-1.5 text-sm"
                    >
                      <span>{item.reason.replace(/_/g, " ")}</span>
                      <span className="rounded-full bg-muted px-2 py-0.5 text-xs font-semibold tabular-nums">
                        {item.count}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

export default function CrmReportPage() {
  return (
    <RequireRole roles={["OWNER"]}>
      <CrmReportContent />
    </RequireRole>
  );
}
