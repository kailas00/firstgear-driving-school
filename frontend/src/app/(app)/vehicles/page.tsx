"use client";

import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Wrench } from "lucide-react";
import { toast } from "sonner";
import { codeLabel } from "@/lib/labels";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { formatPaise } from "@/lib/money";
import type { PaginatedResponse, Vehicle } from "@/lib/types";
import { StatusBadge } from "@/components/status-badge";
import { VehicleDialog } from "@/components/fleet/vehicle-dialog";
import { AddFuelDialog } from "@/components/fleet/add-fuel-dialog";
import {
  FUEL_NOTE,
  rowCostPaise,
  useFuelEstimate,
} from "@/components/fleet/fuel-estimate";
import { MechanicContactsCard } from "@/components/fleet/mechanic-contacts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

interface FleetAlert {
  kind: string;
  vehicle_id: string;
  vehicle_name: string;
  title: string;
  due_on: string | null;
  status: string;
}

interface BreakdownRow {
  id: string;
  vehicle: string;
  vehicle_name: string;
  reported_by_name: string;
  reported_at: string;
  description: string;
  media_type: string;
  status: string;
}

interface AffectedLesson {
  lesson_id: string;
  start: string;
  learner_name: string;
}

interface FineRow {
  id: string;
  vehicle_name: string;
  challan_number: string;
  occurred_at: string;
  amount_paise: number;
  driver_summary: string;
}

function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith("csrftoken="));
  return match ? decodeURIComponent(match.slice("csrftoken=".length)) : null;
}

function VehiclesContent() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const canSeeAlerts =
    me?.role === "OWNER" || me?.role === "STAFF" || me?.role === "MECHANIC";
  const canResolve = canSeeAlerts;
  const canWriteFines = me?.role === "OWNER" || me?.role === "STAFF";

  const [bVehicleId, setBVehicleId] = useState("");
  const [bDesc, setBDesc] = useState("");
  const [bFile, setBFile] = useState<File | null>(null);
  const [lastAffected, setLastAffected] = useState<AffectedLesson[]>([]);

  const [fVehicleId, setFVehicleId] = useState("");
  const [fChallan, setFChallan] = useState("");
  const [fOccurred, setFOccurred] = useState("");
  const [fAmountRupees, setFAmountRupees] = useState("");

  const vehiclesQuery = useQuery<PaginatedResponse<Vehicle>, ApiError>({
    queryKey: ["vehicles"],
    queryFn: () => apiFetch<PaginatedResponse<Vehicle>>("/api/vehicles"),
  });
  const alertsQuery = useQuery<FleetAlert[], ApiError>({
    queryKey: ["fleet-alerts"],
    queryFn: () => apiFetch<FleetAlert[]>("/api/fleet/alerts"),
    enabled: canSeeAlerts,
  });
  const breakdownsQuery = useQuery<BreakdownRow[], ApiError>({
    queryKey: ["fleet-breakdowns"],
    queryFn: () => apiFetch<BreakdownRow[]>("/api/fleet/breakdowns"),
  });
  const finesQuery = useQuery<FineRow[], ApiError>({
    queryKey: ["fleet-fines"],
    queryFn: () => apiFetch<FineRow[]>("/api/fleet/fines"),
    enabled: canSeeAlerts,
  });

  const fuelQuery = useFuelEstimate(canWriteFines);
  const fuelById = Object.fromEntries(
    (fuelQuery.data?.vehicles ?? []).map((f) => [f.vehicle_id, f])
  );
  const vehicles = vehiclesQuery.data?.results ?? [];
  const vehicleLabels = Object.fromEntries(
    vehicles.map((v) => [v.id, `${v.name} (${v.registration_number})`])
  );

  const reportBreakdown = useMutation({
    mutationFn: async () => {
      const form = new FormData();
      form.append("vehicle", bVehicleId);
      form.append("description", bDesc.trim());
      if (bFile) form.append("file", bFile);
      const headers = new Headers();
      const csrf = getCsrfToken();
      if (csrf) headers.set("X-CSRFToken", csrf);
      const res = await fetch("/api/fleet/breakdowns", {
        method: "POST",
        headers,
        body: form,
        credentials: "include",
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(body?.detail || `Failed (${res.status})`);
      return body as { affected_lessons?: AffectedLesson[] };
    },
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ["vehicles"] });
      qc.invalidateQueries({ queryKey: ["fleet-breakdowns"] });
      setLastAffected(data.affected_lessons ?? []);
      setBDesc("");
      setBFile(null);
      toast.success("Breakdown reported and vehicle marked unavailable");
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const resolveBreakdown = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/api/fleet/breakdowns/${id}/resolve`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["vehicles"] });
      qc.invalidateQueries({ queryKey: ["fleet-breakdowns"] });
      toast.success("Vehicle marked available again");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const addFine = useMutation({
    mutationFn: () =>
      apiFetch("/api/fleet/fines", {
        method: "POST",
        body: JSON.stringify({
          vehicle: fVehicleId,
          challan_number: fChallan.trim(),
          occurred_at: new Date(fOccurred).toISOString(),
          amount_paise: Math.round(Number(fAmountRupees) * 100),
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["fleet-fines"] });
      setFChallan("");
      setFAmountRupees("");
      toast.success("Fine recorded and driver traced");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  function handleBreakdownSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    reportBreakdown.mutate();
  }

  function handleFineSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    addFine.mutate();
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-3xl font-semibold tracking-tight">Cars</h1>
        <div className="flex gap-2">
          <AddFuelDialog />
          {canSeeAlerts && <VehicleDialog />}
        </div>
      </div>

      <Tabs defaultValue="fleet">
        <TabsList className="max-w-md">
          <TabsTrigger value="fleet">All cars</TabsTrigger>
          <TabsTrigger value="breakdowns">Breakdowns</TabsTrigger>
          {canSeeAlerts && <TabsTrigger value="fines">Fines</TabsTrigger>}
        </TabsList>

        <TabsContent value="fleet" className="space-y-4">
          {canSeeAlerts && (alertsQuery.data ?? []).length > 0 && (
            <Card className="rounded-3xl border-amber-500/40">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <AlertTriangle className="size-4 text-amber-600" />
                  <span>Papers &amp; service alerts</span>
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {(alertsQuery.data ?? []).map((a, idx) => (
                  <div
                    key={`${a.vehicle_id}-${idx}`}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border bg-background px-3.5 py-2 text-sm"
                  >
                    <span>
                      <strong>{a.vehicle_name}</strong> · {a.title}
                    </span>
                    <Badge
                      variant={a.status === "overdue" ? "destructive" : "secondary"}
                      className="rounded-full"
                    >
                      {a.status}
                    </Badge>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {vehiclesQuery.isLoading ? (
            <Skeleton className="h-48 w-full rounded-3xl" />
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {vehicles.map((v) => (
                <Card key={v.id} className="rounded-3xl">
                  <CardContent className="space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">{v.name}</span>
                      <span className="flex items-center gap-1">
                        {canSeeAlerts && <VehicleDialog vehicle={v} />}
                        <StatusBadge status={v.status} />
                      </span>
                    </div>
                    <p className="text-xs text-muted-foreground">
                      {v.registration_number} · {v.make_model}
                    </p>
                    <p className="text-xs text-muted-foreground tabular-nums">
                      {codeLabel(v.vehicle_type)} · {v.fuel_type === "CNG" ? "CNG" : codeLabel(v.fuel_type ?? "PETROL")}
                      {v.fuel_cost_per_hour_paise
                        ? ` · ~₹${Math.round(v.fuel_cost_per_hour_paise / 100)}/hr fuel`
                        : ""}{" "}
                      · {v.odometer_km.toLocaleString("en-IN")} km
                    </p>
                    {fuelById[v.id] && (
                      <p
                        className="text-xs text-muted-foreground tabular-nums"
                        title={FUEL_NOTE}
                      >
                        {fuelById[v.id].source === "recorded"
                          ? `Fuel, 30 days: ${formatPaise(rowCostPaise(fuelById[v.id]))} (recorded)`
                          : `Fuel, 30 days: ~${fuelById[v.id].est_litres} L · ${formatPaise(fuelById[v.id].est_cost_paise)} (${fuelById[v.id].mileage_kmpl_used} km/L)`}
                      </p>
                    )}
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>

        <TabsContent value="breakdowns" className="space-y-4">
          <MechanicContactsCard title="Call mechanic for breakdowns" />

          <Card className="rounded-3xl">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Wrench className="size-4" />
                <span>Report breakdown</span>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleBreakdownSubmit} className="space-y-3">
                <div className="space-y-1.5">
                  <Label>Vehicle</Label>
                  <Select
                    value={bVehicleId}
                    items={vehicleLabels}
                    onValueChange={(v) => setBVehicleId(v ?? "")}
                  >
                    <SelectTrigger className="w-full rounded-xl">
                      <SelectValue placeholder="Choose vehicle" />
                    </SelectTrigger>
                    <SelectContent>
                      {vehicles.map((v) => (
                        <SelectItem key={v.id} value={v.id}>
                          {v.name} ({v.registration_number})
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="bd-desc">What happened?</Label>
                  <Input
                    id="bd-desc"
                    required
                    value={bDesc}
                    onChange={(e) => setBDesc(e.target.value)}
                    placeholder="Brake warning light on Baner road"
                    className="rounded-xl"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="bd-file">Photo or video (optional)</Label>
                  <input
                    id="bd-file"
                    type="file"
                    accept="image/jpeg,image/png,video/mp4"
                    capture="environment"
                    onChange={(e) => setBFile(e.target.files?.[0] ?? null)}
                    className="block text-xs text-muted-foreground"
                  />
                </div>
                <Button
                  type="submit"
                  className="rounded-full"
                  disabled={!bVehicleId || !bDesc.trim() || reportBreakdown.isPending}
                >
                  {reportBreakdown.isPending ? "Reporting..." : "Report breakdown"}
                </Button>
              </form>

              {lastAffected.length > 0 && (
                <div className="mt-4 rounded-2xl bg-accent/40 p-3 text-sm">
                  <p className="font-semibold">
                    Affected lessons ({lastAffected.length}) — learners notified
                  </p>
                  <ul className="mt-1 space-y-1 text-xs">
                    {lastAffected.map((l) => (
                      <li key={l.lesson_id}>
                        {l.learner_name} · {new Date(l.start).toLocaleString("en-IN")}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </CardContent>
          </Card>

          <div className="space-y-2.5">
            {(breakdownsQuery.data ?? []).map((b) => (
              <Card key={b.id} className="rounded-3xl">
                <CardContent className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold">{b.vehicle_name}</span>
                      <StatusBadge status={b.status} />
                      {b.media_type && (
                        <Badge variant="outline" className="rounded-full">
                          {b.media_type}
                        </Badge>
                      )}
                    </div>
                    <p className="text-sm">{b.description}</p>
                    <p className="text-xs text-muted-foreground">
                      Reported by {b.reported_by_name}
                    </p>
                  </div>
                  {canResolve && b.status !== "RESOLVED" && (
                    <Button
                      size="sm"
                      variant="outline"
                      className="rounded-full"
                      disabled={resolveBreakdown.isPending}
                      onClick={() => resolveBreakdown.mutate(b.id)}
                    >
                      <CheckCircle2 className="size-3.5" />
                      <span>Mark fixed</span>
                    </Button>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>

        {canSeeAlerts && (
          <TabsContent value="fines" className="space-y-4">
            {canWriteFines && (
              <Card className="rounded-3xl">
                <CardHeader>
                  <CardTitle className="text-base">Record traffic fine</CardTitle>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleFineSubmit} className="grid gap-3 sm:grid-cols-2">
                    <Select
                      value={fVehicleId}
                      items={vehicleLabels}
                      onValueChange={(v) => setFVehicleId(v ?? "")}
                    >
                      <SelectTrigger className="w-full rounded-xl">
                        <SelectValue placeholder="Choose vehicle" />
                      </SelectTrigger>
                      <SelectContent>
                        {vehicles.map((v) => (
                          <SelectItem key={v.id} value={v.id}>
                            {v.name} ({v.registration_number})
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <Input
                      required
                      placeholder="Challan number"
                      value={fChallan}
                      onChange={(e) => setFChallan(e.target.value)}
                      className="rounded-xl"
                    />
                    <Input
                      required
                      type="datetime-local"
                      value={fOccurred}
                      onChange={(e) => setFOccurred(e.target.value)}
                      className="rounded-xl"
                    />
                    <Input
                      required
                      type="number"
                      min="1"
                      placeholder="Amount (₹)"
                      value={fAmountRupees}
                      onChange={(e) => setFAmountRupees(e.target.value)}
                      className="rounded-xl"
                    />
                    <Button
                      type="submit"
                      className="rounded-full sm:col-span-2 sm:w-fit"
                      disabled={!fVehicleId || addFine.isPending}
                    >
                      Record &amp; trace driver
                    </Button>
                  </form>
                </CardContent>
              </Card>
            )}

            <div className="space-y-2.5">
              {(finesQuery.data ?? []).map((fine) => (
                <Card key={fine.id} className="rounded-3xl">
                  <CardContent className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
                    <div className="space-y-0.5">
                      <p className="font-semibold">
                        {fine.vehicle_name} · {fine.challan_number}
                      </p>
                      <p className="text-sm text-brand-olive">
                        {fine.driver_summary}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {new Date(fine.occurred_at).toLocaleString("en-IN")}
                      </p>
                    </div>
                    <p className="text-lg font-semibold tabular-nums">
                      {formatPaise(fine.amount_paise)}
                    </p>
                  </CardContent>
                </Card>
              ))}
            </div>
          </TabsContent>
        )}
      </Tabs>
    </div>
  );
}

export default function VehiclesPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "INSTRUCTOR"]}>
      <VehiclesContent />
    </RequireRole>
  );
}
