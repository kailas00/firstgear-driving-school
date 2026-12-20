"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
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
}

export interface FuelEstimate {
  from: string;
  to: string;
  vehicles: FuelRow[];
  totals: { hours: number; est_km: number; est_litres: number; est_cost_paise: number };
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
  const { data } = useFuelEstimate(enabled);
  if (!data) return null;
  const top = [...data.vehicles]
    .sort((a, b) => b.est_cost_paise - a.est_cost_paise)
    .filter((v) => v.est_cost_paise > 0)
    .slice(0, 5);
  return (
    <Card className="rounded-3xl">
      <CardHeader>
        <CardTitle className="text-base">Fuel cost, last 30 days</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <p className="text-3xl font-semibold tabular-nums">
          {formatPaise(data.totals.est_cost_paise)}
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
        <p className="text-xs text-muted-foreground">{FUEL_NOTE}</p>
      </CardContent>
    </Card>
  );
}
