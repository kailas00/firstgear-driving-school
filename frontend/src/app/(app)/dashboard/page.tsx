"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight } from "lucide-react";
import { getNavForRole } from "@/config/nav";
import { ApiError, apiFetch } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { formatPaise } from "@/lib/money";
import { useT } from "@/lib/i18n";
import { LearnerHome } from "@/components/learner-home";
import { FuelCostCard } from "@/components/fleet/fuel-estimate";
import { InstructorHome } from "@/components/instructor-home";
import { sourceLabel } from "@/lib/labels";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

interface Metric {
  value: number | null;
  unit: string;
  note: string;
}

interface InsightsSummary {
  from: string;
  to: string;
  revenue_total: Metric;
  revenue_by_course: { course: string; value: number; unit: string; note: string }[];
  car_costs: { vehicle_id: string; vehicle_name: string; value: number; unit: string; note: string }[];
  utilisation: { vehicle_id: string; vehicle_name: string; value: number; unit: string; note: string }[];
  first_try_pass_rate: Metric & { sample_size?: number };
  car_costs_records?: number;
  conversion: {
    value: number;
    by_source: { source: string; enquiries: number; enrolled: number; conversion_pct: number }[];
  };
}

export default function DashboardPage() {
  const { data: me } = useMe();
  const isOwner = me?.role === "OWNER";
  const t = useT();
  const isStaff = me?.role === "STAFF";
  const isInstructor = me?.role === "INSTRUCTOR";
  const isLearnerSide = me?.role === "LEARNER" || me?.role === "PARENT";
  const displayName = me ? me.first_name.trim() || me.username : "";
  const links = me
    ? getNavForRole(me.role).filter((item) => item.href !== "/dashboard")
    : [];

  const insightsQuery = useQuery<InsightsSummary, ApiError>({
    queryKey: ["insights-summary"],
    queryFn: () => apiFetch<InsightsSummary>("/api/insights/summary"),
    enabled: isOwner,
  });

  const data = insightsQuery.data;
  const maxRev = Math.max(1, ...(data?.revenue_by_course.map((r) => r.value) ?? [1]));
  const maxSrc = Math.max(1, ...(data?.conversion.by_source.map((r) => r.enquiries) ?? [1]));

  return (
    <div className="space-y-8">
      <div className="space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-3xl font-semibold tracking-tight">
            {t("Welcome")}{displayName ? `, ${displayName}` : ""}
          </h1>
          {me && (
            <Badge variant="secondary" className="rounded-full">
              {t(me.role.charAt(0) + me.role.slice(1).toLowerCase())}
            </Badge>
          )}
        </div>
      </div>

      {isOwner && data && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-3">
            <Card className="rounded-3xl">
              <CardContent className="pt-6">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Revenue (30d)
                </p>
                <p className="mt-2 text-3xl font-semibold tabular-nums">
                  {formatPaise(data.revenue_total.value ?? 0)}
                </p>
                <p className="text-xs text-muted-foreground">From payments received</p>
              </CardContent>
            </Card>
            <Card className="rounded-3xl">
              <CardContent className="pt-6">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  First-try pass rate
                </p>
                <p className="mt-2 text-3xl font-semibold tabular-nums">
                  {data.first_try_pass_rate.value !== null
                    ? `${data.first_try_pass_rate.value}%`
                    : "No data"}
                </p>
                <p className="text-xs text-muted-foreground">
                  {data.first_try_pass_rate.value !== null
                    ? `From ${data.first_try_pass_rate.sample_size ?? 0} recorded test results. Record results on the Licences page.`
                    : "No test results recorded yet. Record them on the Licences page."}
                </p>
              </CardContent>
            </Card>
            <Card className="rounded-3xl bg-accent/60">
              <CardContent className="pt-6">
                <p className="text-xs font-semibold uppercase tracking-wider text-brand-olive">
                  Enquiries (30d)
                </p>
                <p className="mt-2 text-3xl font-semibold tabular-nums text-foreground">
                  {data.conversion.value}
                </p>
                <p className="text-xs text-foreground/75">
                  From {data.conversion.by_source.length} places
                </p>
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="rounded-3xl">
              <CardHeader>
                <CardTitle className="text-base">Revenue by course</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {data.revenue_by_course.length === 0 ? (
                  <p className="text-xs text-muted-foreground">No payments yet.</p>
                ) : (
                  data.revenue_by_course.map((row) => (
                    <div key={row.course} className="space-y-1">
                      <div className="flex justify-between text-sm">
                        <span className="font-medium">{row.course}</span>
                        <span className="tabular-nums text-muted-foreground">
                          {formatPaise(row.value)}
                        </span>
                      </div>
                      <div className="h-2.5 rounded-full bg-muted">
                        <div
                          className="h-full rounded-full bg-primary"
                          style={{ width: `${Math.round((row.value / maxRev) * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card className="rounded-3xl">
              <CardHeader>
                <CardTitle className="text-base">Where enquiries came from (and how many joined)</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {data.conversion.by_source.length === 0 ? (
                  <p className="text-xs text-muted-foreground">No enquiries yet.</p>
                ) : (
                  data.conversion.by_source.map((row) => (
                    <div key={row.source} className="space-y-1">
                      <div className="flex justify-between text-sm">
                        <span className="font-medium">{sourceLabel(row.source)}</span>
                        <span className="text-xs tabular-nums text-muted-foreground">
                          {row.enrolled}/{row.enquiries} ({row.conversion_pct}%)
                        </span>
                      </div>
                      <div className="h-2.5 rounded-full bg-muted">
                        <div
                          className="h-full rounded-full bg-brand-olive"
                          style={{ width: `${Math.round((row.enquiries / maxSrc) * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          {data.car_costs.length > 0 && (
            <Card className="rounded-3xl">
              <CardHeader>
                <CardTitle className="text-base">Cost per car (30d)</CardTitle>
                <CardDescription>
                  {data.car_costs_records
                    ? "From fuel fills and service you recorded"
                    : "No fuel fills or service recorded yet. Add them on the Vehicles and Maintenance pages."}
                </CardDescription>
              </CardHeader>
              <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {data.car_costs.slice(0, 6).map((v) => (
                  <div key={v.vehicle_id} className="flex justify-between rounded-2xl border bg-background p-3 text-sm">
                    <span className="font-medium">{v.vehicle_name}</span>
                    <span className="tabular-nums text-muted-foreground">
                      {v.value > 0 ? formatPaise(v.value) : "Nothing recorded"}
                    </span>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {data.utilisation.length > 0 && (
            <Card className="rounded-3xl">
              <CardHeader>
                <CardTitle className="text-base">Vehicle utilisation</CardTitle>
              </CardHeader>
              <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {data.utilisation.slice(0, 6).map((v) => (
                  <div key={v.vehicle_id} className="space-y-1 rounded-2xl border bg-background p-3">
                    <div className="flex justify-between text-sm">
                      <span className="font-medium">{v.vehicle_name}</span>
                      <span className="tabular-nums text-xs text-muted-foreground">
                        {v.value}%
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-muted">
                      <div
                        className="h-full rounded-full bg-brand-olive"
                        style={{ width: `${Math.min(100, v.value)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {(isOwner || isStaff) && <FuelCostCard enabled />}

      {isInstructor && <InstructorHome mode="dashboard" />}

      {me?.role === "PARENT" && me.has_active_learner_link === false ? (
        <Card className="rounded-3xl">
          <CardHeader>
            <CardTitle className="text-lg">Waiting for learner approval</CardTitle>
            <CardDescription>
              Parents can only view progress, pickup, or fees after a learner adds them from their Guardians page. Ask your learner to grant access.
            </CardDescription>
          </CardHeader>
        </Card>
      ) : (
        me && isLearnerSide && <LearnerHome role={me.role as "LEARNER" | "PARENT"} />
      )}

      {!isOwner && !isInstructor && !isLearnerSide && links.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {links.map((item) => (
            <Link key={item.href} href={item.href} className="group block">
              <Card className="h-full rounded-3xl transition-colors group-hover:border-foreground/30">
                <CardHeader>
                  <CardTitle className="flex items-center justify-between text-base">
                    <span>{item.label}</span>
                    <ArrowRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-0.5 group-hover:text-foreground" />
                  </CardTitle>
                  <CardDescription>{item.description}</CardDescription>
                </CardHeader>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
