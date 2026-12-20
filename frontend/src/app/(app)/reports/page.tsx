"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { FUEL_NOTE, useFuelEstimate } from "@/components/fleet/fuel-estimate";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

function rupees(paise: number) {
  return `₹${(paise / 100).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

interface CourseRev {
  course_id: string;
  course_name: string;
  enrolments: number;
  invoiced_paise: number;
  refunds_paise: number;
  collected_paise: number;
  outstanding_paise: number;
  govt_fees_paise: number;
  share_pct: number;
}

interface VehicleCost {
  vehicle_id: string;
  vehicle_name: string;
  fuel_paise: number;
  service_paise: number;
  insurance_paise: number;
  repairs_paise: number;
  total_cost_paise: number;
  downtime_hours: number;
  cost_per_lesson_hour_paise: number;
}

interface PayrollRun {
  id: string;
  period_start: string;
  period_end: string;
  status: string;
  lines: {
    id: string;
    instructor_name: string;
    completed_lessons: number;
    trial_lessons: number;
    minutes: number;
    amount_paise: number;
  }[];
}

export default function ReportsPage() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const today = new Date().toISOString().slice(0, 10);
  const monthStart = `${today.slice(0, 7)}-01`;
  const [from, setFrom] = useState(monthStart);
  const [to, setTo] = useState(today);

  const isOwner = me?.role === "OWNER";

  const { data: rev } = useQuery<{ courses: CourseRev[] }>({
    queryKey: ["reports-revenue", from, to],
    queryFn: () => apiFetch(`/api/reports/revenue?from=${from}&to=${to}`),
    enabled: isOwner,
  });

  const { data: veh } = useQuery<{ vehicles: VehicleCost[] }>({
    queryKey: ["reports-vehicles", from, to],
    queryFn: () => apiFetch(`/api/reports/vehicles?from=${from}&to=${to}`),
    enabled: isOwner,
  });

  const { data: fuel } = useFuelEstimate(isOwner, from, to);

  const { data: runs = [] } = useQuery<PayrollRun[]>({
    queryKey: ["reports-payroll"],
    queryFn: () => apiFetch("/api/reports/payroll"),
    enabled: isOwner,
  });

  const genPayroll = useMutation({
    mutationFn: () =>
      apiFetch("/api/reports/payroll/generate", {
        method: "POST",
        body: JSON.stringify({ period_start: from, period_end: to }),
      }),
    onSuccess: () => {
      toast.success("Draft payroll generated.");
      qc.invalidateQueries({ queryKey: ["reports-payroll"] });
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Failed."),
  });

  const approveRun = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/api/reports/payroll/${id}/approve`, { method: "POST" }),
    onSuccess: () => {
      toast.success("Payroll approved.");
      qc.invalidateQueries({ queryKey: ["reports-payroll"] });
    },
  });

  if (me && !isOwner) {
    return (
      <Card>
        <CardContent className="py-8 text-sm text-muted-foreground">
          Reports are restricted to the school owner.
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Reports</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            value={from}
            onChange={(e) => setFrom(e.target.value)}
            className="h-10 rounded-xl border border-input bg-background px-3 text-sm"
          />
          <input
            type="date"
            value={to}
            onChange={(e) => setTo(e.target.value)}
            className="h-10 rounded-xl border border-input bg-background px-3 text-sm"
          />
          <a
            href={`/api/reports/revenue.csv?from=${from}&to=${to}`}
            className="inline-flex h-9 items-center gap-1.5 rounded-full bg-primary px-4 text-sm font-medium text-primary-foreground"
          >
            <Download className="size-3.5" />
            CSV
          </a>
        </div>
      </div>

      <Tabs defaultValue="revenue">
        <TabsList>
          <TabsTrigger value="revenue">Revenue</TabsTrigger>
          <TabsTrigger value="vehicles">Vehicles</TabsTrigger>
          <TabsTrigger value="fuel">Fuel</TabsTrigger>
          <TabsTrigger value="payroll">Payroll</TabsTrigger>
        </TabsList>

        <TabsContent value="revenue" className="pt-4">
          <Card className="rounded-3xl">
            <CardContent className="overflow-x-auto p-0">
              <table className="w-full text-left text-sm">
                <thead className="border-b text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="px-4 py-3">Course</th>
                    <th className="px-4 py-3">Invoiced</th>
                    <th className="px-4 py-3">Collected</th>
                    <th className="px-4 py-3">Outstanding</th>
                    <th className="px-4 py-3">Govt / RTO fees</th>
                    <th className="px-4 py-3 text-right">Share</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {(rev?.courses || []).map((c) => (
                    <tr key={c.course_id}>
                      <td className="px-4 py-3 font-medium">{c.course_name}</td>
                      <td className="px-4 py-3 tabular-nums">{rupees(c.invoiced_paise)}</td>
                      <td className="px-4 py-3 tabular-nums">{rupees(c.collected_paise)}</td>
                      <td className="px-4 py-3 tabular-nums">{rupees(c.outstanding_paise)}</td>
                      <td className="px-4 py-3 tabular-nums text-muted-foreground">
                        {rupees(c.govt_fees_paise)}
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums">{c.share_pct}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="fuel" className="pt-4">
          <Card className="rounded-3xl">
            <CardContent className="overflow-x-auto p-0">
              <table className="w-full text-left text-sm">
                <thead className="border-b text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="px-4 py-3">Vehicle</th>
                    <th className="px-4 py-3">Fuel</th>
                    <th className="px-4 py-3">Hours</th>
                    <th className="px-4 py-3">Km</th>
                    <th className="px-4 py-3">Km per litre</th>
                    <th className="px-4 py-3">Litres</th>
                    <th className="px-4 py-3 text-right">Cost</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {(fuel?.vehicles || []).map((f) => (
                    <tr key={f.vehicle_id}>
                      <td className="px-4 py-3 font-medium">
                        {f.name}
                        <span className="block text-xs font-normal text-muted-foreground">
                          {f.make_model}
                        </span>
                      </td>
                      <td className="px-4 py-3">{f.fuel_type}</td>
                      <td className="px-4 py-3 tabular-nums">{f.hours}</td>
                      <td className="px-4 py-3 tabular-nums">{f.est_km}</td>
                      <td className="px-4 py-3 tabular-nums">{f.mileage_kmpl_used}</td>
                      <td className="px-4 py-3 tabular-nums">{f.est_litres}</td>
                      <td className="px-4 py-3 text-right tabular-nums">
                        {rupees(f.est_cost_paise)}
                      </td>
                    </tr>
                  ))}
                  {fuel && (
                    <tr className="font-semibold">
                      <td className="px-4 py-3">Total</td>
                      <td />
                      <td className="px-4 py-3 tabular-nums">{fuel.totals.hours}</td>
                      <td className="px-4 py-3 tabular-nums">{fuel.totals.est_km}</td>
                      <td />
                      <td className="px-4 py-3 tabular-nums">{fuel.totals.est_litres}</td>
                      <td className="px-4 py-3 text-right tabular-nums">
                        {rupees(fuel.totals.est_cost_paise)}
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </CardContent>
          </Card>
          <p className="mt-2 text-xs text-muted-foreground">{FUEL_NOTE}</p>
        </TabsContent>

        <TabsContent value="vehicles" className="pt-4">
          <Card className="rounded-3xl">
            <CardContent className="overflow-x-auto p-0">
              <table className="w-full text-left text-sm">
                <thead className="border-b text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="px-4 py-3">Vehicle</th>
                    <th className="px-4 py-3">Fuel</th>
                    <th className="px-4 py-3">Service</th>
                    <th className="px-4 py-3">Total cost</th>
                    <th className="px-4 py-3">Downtime</th>
                    <th className="px-4 py-3 text-right">Cost / hr</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {(veh?.vehicles || []).map((v) => (
                    <tr key={v.vehicle_id}>
                      <td className="px-4 py-3 font-medium">{v.vehicle_name}</td>
                      <td className="px-4 py-3 tabular-nums">{rupees(v.fuel_paise)}</td>
                      <td className="px-4 py-3 tabular-nums">{rupees(v.service_paise)}</td>
                      <td className="px-4 py-3 font-semibold tabular-nums">
                        {rupees(v.total_cost_paise)}
                      </td>
                      <td className="px-4 py-3 tabular-nums">{v.downtime_hours}h</td>
                      <td className="px-4 py-3 text-right tabular-nums">
                        {rupees(v.cost_per_lesson_hour_paise)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="payroll" className="space-y-4 pt-4">
          <Button
            className="rounded-full"
            disabled={genPayroll.isPending}
            onClick={() => genPayroll.mutate()}
          >
            Generate draft payroll ({from} → {to})
          </Button>
          {runs.map((r) => (
            <Card key={r.id} className="rounded-3xl">
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle className="text-base">
                  {r.period_start} → {r.period_end}
                </CardTitle>
                <div className="flex items-center gap-2">
                  <Badge variant={r.status === "DRAFT" ? "secondary" : "default"}>
                    {r.status}
                  </Badge>
                  {r.status === "DRAFT" && (
                    <Button
                      size="sm"
                      className="rounded-full"
                      onClick={() => approveRun.mutate(r.id)}
                    >
                      Approve
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                {r.lines.map((l) => (
                  <div key={l.id} className="flex items-center justify-between border-t pt-2">
                    <span>
                      {l.instructor_name} ({l.completed_lessons} lessons, {l.trial_lessons} trials,{" "}
                      {l.minutes}m)
                    </span>
                    <span className="font-semibold tabular-nums">{rupees(l.amount_paise)}</span>
                  </div>
                ))}
              </CardContent>
            </Card>
          ))}
        </TabsContent>
      </Tabs>
    </div>
  );
}
