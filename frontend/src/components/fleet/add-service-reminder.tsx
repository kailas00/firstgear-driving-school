"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import type { Vehicle } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const EMPTY = { vehicle_id: "", name: "", interval_days: "", interval_km: "" };

/** Sets up a service that comes round again, for example an oil change every 90 days or 5,000 km. */
export function AddServiceReminder() {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(EMPTY);
  const set = (key: keyof typeof EMPTY) => (e: { target: { value: string } }) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));
  const vehicles = useQuery<{ results: Vehicle[] }>({
    queryKey: ["vehicles", "picker"],
    queryFn: () => apiFetch("/api/vehicles"),
    enabled: open,
  });
  const save = useMutation<unknown, ApiError>({
    mutationFn: () => apiFetch("/api/recovery/maintenance", { method: "POST", body: JSON.stringify(form) }),
    onSuccess: () => {
      toast.success("Reminder added.");
      setOpen(false);
      setForm(EMPTY);
      qc.invalidateQueries({ queryKey: ["maintenance-tasks"] });
    },
    onError: (e) => toast.error(e.message),
  });
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button className="rounded-full" />}>Add a reminder</DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate();
          }}
        >
          <DialogHeader>
            <DialogTitle>Add a service reminder</DialogTitle>
          </DialogHeader>
          <div className="space-y-1.5">
            <Label htmlFor="sr-car">Car</Label>
            <select id="sr-car" required value={form.vehicle_id} onChange={set("vehicle_id")} className="h-10 w-full rounded-xl border border-input bg-background px-3 text-sm">
              <option value="">Choose</option>
              {vehicles.data?.results.map((v) => (
                <option key={v.id} value={v.id}>{v.name}, {v.make_model}</option>
              ))}
            </select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="sr-name">What needs doing</Label>
            <Input id="sr-name" required maxLength={120} value={form.name} onChange={set("name")} placeholder="Oil change" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="sr-days">Every how many days</Label>
              <Input id="sr-days" type="number" min={1} max={3650} value={form.interval_days} onChange={set("interval_days")} placeholder="90" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="sr-km">Every how many km</Label>
              <Input id="sr-km" type="number" min={1} max={200000} value={form.interval_km} onChange={set("interval_km")} placeholder="5000" />
            </div>
          </div>
          <p className="text-xs text-muted-foreground">Fill in one or both. We count from today and remind you at whichever comes first.</p>
          <DialogFooter>
            <Button type="submit" className="rounded-full" disabled={save.isPending || !(form.interval_days || form.interval_km)}>
              Add reminder
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
