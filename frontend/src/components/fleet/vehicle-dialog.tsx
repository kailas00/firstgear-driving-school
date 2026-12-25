"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import type { Vehicle } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const SELECT = "h-10 w-full rounded-xl border border-input bg-background px-3 text-sm";

/** Adds a car or scooter, or changes one. Paper dates feed the alerts on this page. */
export function VehicleDialog({ vehicle }: { vehicle?: Vehicle }) {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const save = useMutation<void, ApiError, FormData>({
    mutationFn: async (f) => {
      const text = (k: string) => String(f.get(k) ?? "").trim();
      const saved = await apiFetch<Vehicle>(vehicle ? `/api/vehicles/${vehicle.id}` : "/api/vehicles", {
        method: vehicle ? "PATCH" : "POST",
        body: JSON.stringify({
          name: text("name"),
          registration_number: text("registration_number").toUpperCase(),
          make_model: text("make_model"),
          vehicle_type: text("vehicle_type"),
          fuel_type: text("fuel_type"),
          odometer_km: Number(text("odometer_km")) || 0,
          is_dual_control: f.get("is_dual_control") === "on",
        }),
      });
      for (const doc of ["INSURANCE", "PUC"]) {
        const day = text(doc);
        if (day && day !== vehicle?.papers?.[doc]) {
          await apiFetch(`/api/vehicles/${saved.id}/papers`, {
            method: "POST",
            body: JSON.stringify({ doc_type: doc, valid_until: day }),
          });
        }
      }
    },
    onSuccess: () => {
      toast.success(vehicle ? "Saved." : "Added. It can be booked now.");
      setOpen(false);
      qc.invalidateQueries();
    },
    onError: (e) => toast.error(e.message),
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger
        render={vehicle ? <Button size="sm" variant="ghost" className="rounded-full" /> : <Button className="rounded-full" />}
      >
        {vehicle ? "Edit" : "Add a car"}
      </DialogTrigger>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg">
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate(new FormData(e.currentTarget));
          }}
        >
          <DialogHeader>
            <DialogTitle>{vehicle ? `Edit ${vehicle.name}` : "Add a car or scooter"}</DialogTitle>
          </DialogHeader>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="v-name">Name</Label>
              <Input id="v-name" name="name" required maxLength={50} defaultValue={vehicle?.name} placeholder="Car 13" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="v-reg">Number plate</Label>
              <Input id="v-reg" name="registration_number" required maxLength={20} defaultValue={vehicle?.registration_number} placeholder="MH12AB1234" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="v-type">Type</Label>
              <select id="v-type" name="vehicle_type" defaultValue={vehicle?.vehicle_type ?? "CAR"} className={SELECT}>
                <option value="CAR">Car</option>
                <option value="SCOOTER">Scooter</option>
              </select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="v-model">Make and model</Label>
              <Input id="v-model" name="make_model" required maxLength={100} defaultValue={vehicle?.make_model} placeholder="Maruti Suzuki Swift" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="v-fuel">Fuel</Label>
              <select id="v-fuel" name="fuel_type" defaultValue={vehicle?.fuel_type ?? "PETROL"} className={SELECT}>
                <option value="PETROL">Petrol</option>
                <option value="DIESEL">Diesel</option>
                <option value="CNG">CNG</option>
              </select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="v-km">Km on the meter</Label>
              <Input id="v-km" name="odometer_km" type="number" min={0} defaultValue={vehicle?.odometer_km ?? 0} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="v-ins">Insurance ends on</Label>
              <Input id="v-ins" name="INSURANCE" type="date" defaultValue={vehicle?.papers?.INSURANCE} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="v-puc">PUC ends on</Label>
              <Input id="v-puc" name="PUC" type="date" defaultValue={vehicle?.papers?.PUC} />
            </div>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" name="is_dual_control" defaultChecked={vehicle?.is_dual_control ?? true} />
            Has a second set of pedals for the instructor
          </label>
          <DialogFooter>
            <Button type="submit" className="rounded-full" disabled={save.isPending}>
              {vehicle ? "Save" : "Add it"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
