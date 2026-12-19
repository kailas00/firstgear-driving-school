"use client";

import { useState, type FormEvent } from "react";
import { Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { RequireRole } from "@/lib/auth";
import {
  useCreateTrialWindow,
  useDeleteTrialWindow,
  useTrialWindows,
  useUpdateTrialWindow,
} from "@/lib/crm";
import type { TrialWindow } from "@/lib/types";
import { ActiveBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Skeleton } from "@/components/ui/skeleton";

const WEEKDAYS = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
];

const WEEKDAY_LABELS = Object.fromEntries(
  WEEKDAYS.map((name, i) => [String(i), name])
);

const VEHICLE_LABELS = {
  CAR: "Car",
  SCOOTER: "Scooter",
};

function TrialWindowsContent() {
  const windowsQuery = useTrialWindows();
  const createMutation = useCreateTrialWindow();
  const updateMutation = useUpdateTrialWindow();
  const deleteMutation = useDeleteTrialWindow();

  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<"weekday" | "date">("weekday");
  const [weekday, setWeekday] = useState("0");
  const [specificDate, setSpecificDate] = useState("");
  const [startTime, setStartTime] = useState("07:00");
  const [vehicleType, setVehicleType] = useState<"CAR" | "SCOOTER">("CAR");
  const [capacity, setCapacity] = useState("2");

  function handleCreate(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const payload = {
      weekday: mode === "weekday" ? Number(weekday) : null,
      date: mode === "date" ? specificDate : null,
      start_time: startTime.length === 5 ? `${startTime}:00` : startTime,
      vehicle_type: vehicleType,
      capacity: Math.max(1, Number(capacity) || 1),
      is_active: true,
    };
    createMutation.mutate(payload, {
      onSuccess: () => {
        toast.success("Trial window added");
        setOpen(false);
      },
      onError: (err) => toast.error(err.message),
    });
  }

  function handleToggleActive(w: TrialWindow) {
    updateMutation.mutate(
      { id: w.id, payload: { is_active: !w.is_active } },
      {
        onSuccess: () =>
          toast.success(w.is_active ? "Window paused" : "Window activated"),
        onError: (err) => toast.error(err.message),
      }
    );
  }

  const windows = windowsQuery.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand-olive">
            Owner settings
          </p>
          <h1 className="text-3xl font-semibold tracking-tight">Trial times</h1>
          <p className="text-sm text-muted-foreground">
            Control which trial windows appear on the public booking page for
            the next 7 days.
          </p>
        </div>

        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger render={<Button className="rounded-full" />}>
            <Plus className="size-4" />
            <span>Add window</span>
          </DialogTrigger>
          <DialogContent className="rounded-3xl sm:max-w-md">
            <DialogHeader>
              <DialogTitle>Add trial window</DialogTitle>
              <DialogDescription>
                Choose either a repeating weekday or a single specific date.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleCreate} className="space-y-4">
              <div className="flex gap-2">
                {(["weekday", "date"] as const).map((m) => (
                  <Button
                    key={m}
                    type="button"
                    size="sm"
                    variant={mode === m ? "default" : "outline"}
                    className="rounded-full"
                    onClick={() => setMode(m)}
                  >
                    {m === "weekday" ? "Weekly" : "Specific date"}
                  </Button>
                ))}
              </div>

              {mode === "weekday" ? (
                <div className="space-y-1.5">
                  <Label htmlFor="tw-day">Day of week</Label>
                  <Select
                    value={weekday}
                    items={WEEKDAY_LABELS}
                    onValueChange={(v) => {
                      if (v !== null) setWeekday(v);
                    }}
                  >
                    <SelectTrigger id="tw-day" className="w-full rounded-xl">
                      <SelectValue placeholder="Day" />
                    </SelectTrigger>
                    <SelectContent>
                      {WEEKDAYS.map((name, i) => (
                        <SelectItem key={name} value={String(i)}>
                          {name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              ) : (
                <div className="space-y-1.5">
                  <Label htmlFor="tw-date">Date</Label>
                  <Input
                    id="tw-date"
                    type="date"
                    required
                    value={specificDate}
                    onChange={(e) => setSpecificDate(e.target.value)}
                    className="rounded-xl"
                  />
                </div>
              )}

              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label htmlFor="tw-time">Start time</Label>
                  <Input
                    id="tw-time"
                    type="time"
                    required
                    value={startTime}
                    onChange={(e) => setStartTime(e.target.value)}
                    className="rounded-xl"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="tw-cap">Capacity</Label>
                  <Input
                    id="tw-cap"
                    type="number"
                    min={1}
                    max={20}
                    required
                    value={capacity}
                    onChange={(e) => setCapacity(e.target.value)}
                    className="rounded-xl"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="tw-vtype">Vehicle type</Label>
                <Select
                  value={vehicleType}
                  items={VEHICLE_LABELS}
                  onValueChange={(v) => {
                    if (v === "CAR" || v === "SCOOTER") setVehicleType(v);
                  }}
                >
                  <SelectTrigger id="tw-vtype" className="w-full rounded-xl">
                    <SelectValue placeholder="Vehicle type" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="CAR">Car</SelectItem>
                    <SelectItem value="SCOOTER">Scooter</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <DialogFooter>
                <Button
                  type="button"
                  variant="outline"
                  className="rounded-full"
                  onClick={() => setOpen(false)}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  className="rounded-full"
                  disabled={createMutation.isPending}
                >
                  Save window
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <div className="overflow-x-auto rounded-3xl border bg-card">
        {windowsQuery.isLoading ? (
          <div className="p-6">
            <Skeleton className="h-40 w-full rounded-2xl" />
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Schedule</TableHead>
                <TableHead>Time</TableHead>
                <TableHead>Vehicle</TableHead>
                <TableHead>Capacity</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {windows.length === 0 ? (
                <TableRow>
                  <TableCell
                    colSpan={6}
                    className="py-8 text-center text-sm text-muted-foreground"
                  >
                    No trial windows configured yet.
                  </TableCell>
                </TableRow>
              ) : (
                windows.map((w) => (
                  <TableRow key={w.id}>
                    <TableCell className="font-medium">
                      {w.date ??
                        (w.weekday !== null ? WEEKDAYS[w.weekday] : "—")}
                    </TableCell>
                    <TableCell className="tabular-nums">
                      {w.start_time.slice(0, 5)}
                    </TableCell>
                    <TableCell>{w.vehicle_type}</TableCell>
                    <TableCell className="tabular-nums">{w.capacity}</TableCell>
                    <TableCell>
                      <ActiveBadge isActive={w.is_active} />
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          className="rounded-full"
                          disabled={updateMutation.isPending}
                          onClick={() => handleToggleActive(w)}
                        >
                          {w.is_active ? "Pause" : "Activate"}
                        </Button>
                        <Button
                          size="icon-sm"
                          variant="ghost"
                          aria-label="Delete window"
                          disabled={deleteMutation.isPending}
                          onClick={() =>
                            deleteMutation.mutate(w.id, {
                              onSuccess: () => toast.success("Window deleted"),
                              onError: (err) => toast.error(err.message),
                            })
                          }
                        >
                          <Trash2 className="size-4 text-destructive" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        )}
      </div>
    </div>
  );
}

export default function TrialWindowsPage() {
  return (
    <RequireRole roles={["OWNER"]}>
      <TrialWindowsContent />
    </RequireRole>
  );
}
