"use client";

import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Fuel, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { useT } from "@/lib/i18n";
import { formatPaise } from "@/lib/money";
import type { PaginatedResponse, Vehicle } from "@/lib/types";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface FuelLogRow {
  id: string;
  vehicle_name: string;
  filled_on: string;
  litres: string;
  cost_paise: number;
  filled_by_name: string;
}

function todayIso(): string {
  const d = new Date();
  const off = d.getTimezoneOffset() * 60000;
  return new Date(d.getTime() - off).toISOString().slice(0, 10);
}

export function AddFuelDialog() {
  const t = useT();
  const qc = useQueryClient();
  const { data: me } = useMe();
  const isOwner = me?.role === "OWNER";
  const [open, setOpen] = useState(false);
  const [vehicleId, setVehicleId] = useState("");
  const [date, setDate] = useState(todayIso());
  const [litres, setLitres] = useState("");
  const [rupees, setRupees] = useState("");

  const vehiclesQuery = useQuery<PaginatedResponse<Vehicle>, ApiError>({
    queryKey: ["vehicles"],
    queryFn: () => apiFetch<PaginatedResponse<Vehicle>>("/api/vehicles"),
    enabled: open,
  });
  const vehicles = (vehiclesQuery.data?.results ?? []).filter(
    (v) => v.status !== "RETIRED"
  );
  const labels = Object.fromEntries(
    vehicles.map((v) => [v.id, `${v.name} (${v.registration_number})`])
  );

  const logsQuery = useQuery<FuelLogRow[], ApiError>({
    queryKey: ["fuel-logs"],
    queryFn: () => apiFetch<FuelLogRow[]>("/api/fleet/fuel-logs"),
    enabled: open && isOwner,
  });

  function refresh() {
    qc.invalidateQueries({ queryKey: ["fuel-estimate"] });
    qc.invalidateQueries({ queryKey: ["fuel-logs"] });
    qc.invalidateQueries({ queryKey: ["vehicles"] });
  }

  const save = useMutation({
    mutationFn: () =>
      apiFetch("/api/fleet/fuel-logs", {
        method: "POST",
        body: JSON.stringify({
          vehicle: vehicleId,
          filled_on: date,
          litres,
          cost_paise: Math.round(Number(rupees) * 100),
        }),
      }),
    onSuccess: () => {
      refresh();
      setLitres("");
      setRupees("");
      toast.success(t("Fuel fill saved"));
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const remove = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/api/fleet/fuel-logs/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      refresh();
      toast.success(t("Fuel fill deleted"));
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    save.mutate();
  }

  const valid =
    !!vehicleId && Number(litres) > 0 && Number(rupees) > 0 && !!date;

  return (
    <>
      <Button className="rounded-full" onClick={() => setOpen(true)}>
        <Fuel className="size-4" />
        <span>{t("Add fuel")}</span>
      </Button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="rounded-3xl sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t("Add fuel fill")}</DialogTitle>
            <DialogDescription>
              {t("Write down each time you fill the tank, so costs are real.")}
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={onSubmit} className="space-y-3">
            <div className="space-y-1.5">
              <Label>{t("Car")}</Label>
              <Select
                value={vehicleId}
                items={labels}
                onValueChange={(v) => setVehicleId(v ?? "")}
              >
                <SelectTrigger className="w-full rounded-xl">
                  <SelectValue placeholder={t("Choose car")} />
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
              <Label htmlFor="fuel-date">{t("Date")}</Label>
              <Input
                id="fuel-date"
                type="date"
                required
                max={todayIso()}
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="rounded-xl"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label htmlFor="fuel-litres">{t("Litres")}</Label>
                <Input
                  id="fuel-litres"
                  type="number"
                  inputMode="decimal"
                  min="0.1"
                  max="200"
                  step="0.01"
                  required
                  value={litres}
                  onChange={(e) => setLitres(e.target.value)}
                  className="rounded-xl"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="fuel-amount">{t("Amount paid (₹)")}</Label>
                <Input
                  id="fuel-amount"
                  type="number"
                  inputMode="decimal"
                  min="1"
                  max="50000"
                  step="0.01"
                  required
                  value={rupees}
                  onChange={(e) => setRupees(e.target.value)}
                  className="rounded-xl"
                />
              </div>
            </div>
            <Button
              type="submit"
              className="w-full rounded-full bg-black text-white hover:bg-black/85"
              disabled={!valid || save.isPending}
            >
              {save.isPending ? t("Saving...") : t("Save")}
            </Button>
          </form>

          {isOwner && (logsQuery.data ?? []).length > 0 && (
            <div className="space-y-1.5 border-t pt-3">
              <p className="text-xs font-medium text-muted-foreground">
                {t("Last fills")}
              </p>
              <ul className="space-y-1.5">
                {(logsQuery.data ?? []).slice(0, 5).map((l) => (
                  <li
                    key={l.id}
                    className="flex items-center justify-between gap-2 rounded-2xl border bg-background px-3 py-1.5 text-xs"
                  >
                    <span>
                      <strong>{l.vehicle_name}</strong> · {l.filled_on} ·{" "}
                      {l.litres} L · {formatPaise(l.cost_paise)}
                    </span>
                    <Button
                      type="button"
                      size="icon-sm"
                      variant="ghost"
                      aria-label={t("Delete")}
                      disabled={remove.isPending}
                      onClick={() => {
                        if (window.confirm(t("Delete this fuel fill?"))) {
                          remove.mutate(l.id);
                        }
                      }}
                    >
                      <Trash2 className="size-3.5" />
                    </Button>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </>
  );
}
