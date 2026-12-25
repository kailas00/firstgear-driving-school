"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { codeLabel } from "@/lib/labels";
import { ApiError, apiFetch } from "@/lib/api";
import {
  useBookTrial,
  useConfirmTrial,
  useDeclineTrial,
  useRequestTrial,
  useTrialWindows,
} from "@/lib/crm";
import type {
  EnquiryDetail,
  Instructor,
  PaginatedResponse,
  TrialRequest,
  Vehicle,
} from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

export function TrialPanel({ enquiry }: { enquiry: EnquiryDetail }) {
  const windowsQuery = useTrialWindows();
  const instructorsQuery = useQuery<PaginatedResponse<Instructor>, ApiError>({
    queryKey: ["instructors"],
    queryFn: () => apiFetch<PaginatedResponse<Instructor>>("/api/instructors"),
  });
  const vehiclesQuery = useQuery<PaginatedResponse<Vehicle>, ApiError>({
    queryKey: ["vehicles"],
    queryFn: () => apiFetch<PaginatedResponse<Vehicle>>("/api/vehicles"),
  });

  const requestMutation = useRequestTrial(enquiry.id);
  const confirmMutation = useConfirmTrial();
  const declineMutation = useDeclineTrial();
  const bookMutation = useBookTrial(enquiry.id);

  const [windowId, setWindowId] = useState("");
  const [date, setDate] = useState(
    () => new Date(Date.now() + 86400000).toISOString().slice(0, 10)
  );
  const [instructorId, setInstructorId] = useState("");
  const [vehicleId, setVehicleId] = useState("");
  const [confirming, setConfirming] = useState<string | null>(null);
  const [declineReason, setDeclineReason] = useState("");

  const activeWindows = (windowsQuery.data?.results ?? []).filter((w) => w.is_active);
  const instructors = instructorsQuery.data?.results ?? [];
  const vehicles = vehiclesQuery.data?.results ?? [];

  function windowLabel(w: (typeof activeWindows)[number]) {
    const dayNames = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
    const when = w.date ?? (w.weekday !== null ? dayNames[w.weekday] : "");
    return `${codeLabel(w.vehicle_type)} · ${when} ${w.start_time.slice(0, 5)}`;
  }

  const windowLabels = Object.fromEntries(
    activeWindows.map((w) => [w.id, windowLabel(w)])
  );
  const instructorLabels = Object.fromEntries(
    instructors.map((i) => [i.user_id, i.full_name])
  );
  const vehicleLabels = Object.fromEntries(
    vehicles.map((v) => [v.id, `${v.name} (${codeLabel(v.vehicle_type)})`])
  );

  function handleConfirm(req: TrialRequest) {
    if (!instructorId || !vehicleId) {
      toast.error("Select both an instructor and a vehicle.");
      return;
    }
    confirmMutation.mutate(
      { requestId: req.id, instructor_id: instructorId, vehicle_id: vehicleId },
      {
        onSuccess: () => {
          toast.success("Trial confirmed and learner notified");
          setConfirming(null);
        },
        onError: (err) => toast.error(err.message),
      }
    );
  }

  return (
    <div className="space-y-4">
      {enquiry.trial_requests.length > 0 && (
        <ul className="space-y-2.5">
          {enquiry.trial_requests.map((req) => (
            <li
              key={req.id}
              className="space-y-2.5 rounded-2xl border bg-background p-3 text-sm"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-medium">
                    {req.date} at {req.start_time} · {codeLabel(req.vehicle_type)}
                  </p>
                  {req.decline_reason && (
                    <p className="text-xs text-muted-foreground">
                      Declined: {req.decline_reason}
                    </p>
                  )}
                </div>
                <Badge
                  variant={
                    req.status === "CONFIRMED"
                      ? "default"
                      : req.status === "DECLINED"
                        ? "destructive"
                        : "secondary"
                  }
                  className="rounded-full"
                >
                  {req.status}
                </Badge>
              </div>

              {req.status === "REQUESTED" && (
                <div className="space-y-2">
                  {confirming === req.id ? (
                    <div className="space-y-2 rounded-xl border bg-card p-2.5">
                      <Select
                        value={instructorId}
                        items={instructorLabels}
                        onValueChange={(v) => setInstructorId(v ?? "")}
                      >
                        <SelectTrigger className="w-full rounded-xl">
                          <SelectValue placeholder="Choose instructor" />
                        </SelectTrigger>
                        <SelectContent>
                          {instructors.map((inst) => (
                            <SelectItem key={inst.user_id} value={inst.user_id}>
                              {inst.full_name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>

                      <Select
                        value={vehicleId}
                        items={vehicleLabels}
                        onValueChange={(v) => setVehicleId(v ?? "")}
                      >
                        <SelectTrigger className="w-full rounded-xl">
                          <SelectValue placeholder="Choose vehicle" />
                        </SelectTrigger>
                        <SelectContent>
                          {vehicles
                            .filter((v) => v.vehicle_type === req.vehicle_type)
                            .map((v) => (
                              <SelectItem key={v.id} value={v.id}>
                                {v.name} ({codeLabel(v.vehicle_type)})
                              </SelectItem>
                            ))}
                        </SelectContent>
                      </Select>

                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          className="rounded-full"
                          disabled={confirmMutation.isPending}
                          onClick={() => handleConfirm(req)}
                        >
                          Confirm trial
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          className="rounded-full"
                          onClick={() => setConfirming(null)}
                        >
                          Cancel
                        </Button>
                      </div>
                    </div>
                  ) : (
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        size="sm"
                        className="rounded-full"
                        onClick={() => setConfirming(req.id)}
                      >
                        Confirm
                      </Button>
                      <Input
                        placeholder="Reason to decline"
                        value={declineReason}
                        onChange={(e) => setDeclineReason(e.target.value)}
                        className="h-8 flex-1 rounded-xl text-xs"
                      />
                      <Button
                        size="sm"
                        variant="outline"
                        className="rounded-full text-destructive"
                        disabled={declineMutation.isPending}
                        onClick={() =>
                          declineMutation.mutate(
                            { requestId: req.id, reason: declineReason.trim() },
                            {
                              onSuccess: () => {
                                toast.success("Trial declined");
                                setDeclineReason("");
                              },
                              onError: (err) => toast.error(err.message),
                            }
                          )
                        }
                      >
                        Decline
                      </Button>
                    </div>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}

      <div className="space-y-2.5 rounded-2xl border border-dashed p-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Request or book trial
        </p>
        <div className="space-y-1.5">
          <Label className="text-xs">Window</Label>
          <Select
            value={windowId}
            items={windowLabels}
            onValueChange={(v) => setWindowId(v ?? "")}
          >
            <SelectTrigger className="w-full rounded-xl">
              <SelectValue placeholder="Choose trial window" />
            </SelectTrigger>
            <SelectContent>
              {activeWindows.map((w) => (
                <SelectItem key={w.id} value={w.id}>
                  {windowLabel(w)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-1.5">
          <Label className="text-xs">Date (next 7 days)</Label>
          <Input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="rounded-xl"
          />
        </div>

        <div className="grid grid-cols-2 gap-2">
          <Select
            value={instructorId}
            items={instructorLabels}
            onValueChange={(v) => setInstructorId(v ?? "")}
          >
            <SelectTrigger className="w-full rounded-xl">
              <SelectValue placeholder="Instructor" />
            </SelectTrigger>
            <SelectContent>
              {instructors.map((inst) => (
                <SelectItem key={inst.user_id} value={inst.user_id}>
                  {inst.full_name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select
            value={vehicleId}
            items={vehicleLabels}
            onValueChange={(v) => setVehicleId(v ?? "")}
          >
            <SelectTrigger className="w-full rounded-xl">
              <SelectValue placeholder="Vehicle" />
            </SelectTrigger>
            <SelectContent>
              {vehicles.map((v) => (
                <SelectItem key={v.id} value={v.id}>
                  {v.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button
            size="sm"
            variant="outline"
            className="rounded-full"
            disabled={!windowId || !date || requestMutation.isPending}
            onClick={() =>
              requestMutation.mutate(
                { window_id: windowId, date },
                {
                  onSuccess: () => toast.success("Trial requested"),
                  onError: (err) => toast.error(err.message),
                }
              )
            }
          >
            Request only
          </Button>
          <Button
            size="sm"
            className="rounded-full"
            disabled={
              !windowId ||
              !date ||
              !instructorId ||
              !vehicleId ||
              bookMutation.isPending
            }
            onClick={() =>
              bookMutation.mutate(
                {
                  window_id: windowId,
                  date,
                  instructor_id: instructorId,
                  vehicle_id: vehicleId,
                },
                {
                  onSuccess: () => toast.success("Trial booked directly"),
                  onError: (err) => toast.error(err.message),
                }
              )
            }
          >
            Book directly
          </Button>
        </div>
      </div>
    </div>
  );
}
