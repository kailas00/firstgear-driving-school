"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { formatPaise } from "@/lib/money";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export interface FuelRow {
  vehicle_id: string;
  name: string;
  registration: string;
  make_model: string;
  fuel_type: string;
  mileage_kmpl_used: number;
  hours: number;
  est_km: number;
  est_litres: number;
  est_cost_paise: number;
  actual_paise?: number;
  actual_entries?: number;
  source?: "recorded" | "estimate";
}

export interface FuelEstimate {
  from: string;
  to: string;
  vehicles: FuelRow[];
  totals: { hours: number; est_km: number; est_litres: number; est_cost_paise: number;
    actual_paise?: number;
    actual_entries?: number;
    total_source?: "recorded" | "estimate" | "mixed";
    recorded_vehicles?: number;
    vehicle_count?: number;
  };
}

/** The honest cost of one car: the real figure when fuel fills exist, else the estimate. */
export function rowCostPaise(v: FuelRow): number {
  return v.source === "recorded" ? (v.actual_paise ?? 0) : v.est_cost_paise;
}

export function totalCostPaise(d: FuelEstimate): number {
  return d.vehicles.reduce((sum, v) => sum + rowCostPaise(v), 0);
}

export function fuelSourceLine(d: FuelEstimate): string {
  const tot = d.totals;
  if (tot.total_source === "recorded") {
    return `Based on ${tot.actual_entries ?? 0} fuel fills you recorded`;
  }
  if (tot.total_source === "mixed") {
    const n = tot.recorded_vehicles ?? 0;
    return `Mixed: recorded for ${n} ${n === 1 ? "car" : "cars"}, estimated for the rest`;
  }
  return "Estimate from lesson hours. Record fuel fills to see the real figure";
}

export const FUEL_NOTE = "Estimate from lesson hours and typical city mileage";

export function useFuelEstimate(enabled: boolean, start?: string, end?: string) {
  const qs = start && end ? `?start=${start}&end=${end}` : "";
  return useQuery<FuelEstimate, ApiError>({
    queryKey: ["fuel-estimate", start ?? "30d", end ?? ""],
    queryFn: () => apiFetch<FuelEstimate>(`/api/reports/fuel-estimate${qs}`),
    enabled,
  });
}

export function FuelCostCard({ enabled }: { enabled: boolean }) {
  const t = useT();
  const { data } = useFuelEstimate(enabled);
  if (!data) return null;
  const top = [...data.vehicles]
    .sort((a, b) => rowCostPaise(b) - rowCostPaise(a))
    .filter((v) => rowCostPaise(v) > 0)
    .slice(0, 5);
  return (
    <Card className="rounded-3xl">
      <CardHeader>
        <CardTitle className="text-base">{t("Fuel cost, last 30 days")}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <p className="text-3xl font-semibold tabular-nums">
          {formatPaise(totalCostPaise(data))}
        </p>
        {top.length === 0 ? (
          <p className="text-xs text-muted-foreground">No finished lessons yet.</p>
        ) : (
          <ul className="space-y-1.5">
            {top.map((v) => (
              <li
                key={v.vehicle_id}
                className="flex justify-between rounded-2xl border bg-background px-3.5 py-2 text-sm"
              >
                <span className="font-medium">{v.name}</span>
                <span className="tabular-nums text-muted-foreground">
                  {v.est_litres} L · {formatPaise(v.est_cost_paise)}
                </span>
              </li>
            ))}
          </ul>
        )}
        <p className="text-xs text-muted-foreground">{t(fuelSourceLine(data))}</p>
      </CardContent>
    </Card>
  );
}
