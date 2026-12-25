"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Wrench } from "lucide-react";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { AddServiceReminder } from "@/components/fleet/add-service-reminder";
import { MechanicContactsCard } from "@/components/fleet/mechanic-contacts";

interface MaintenanceRow {
  id: string;
  vehicle_name: string;
  name: string;
  next_due_date: string | null;
  next_due_km: number | null;
  countdown: { days_left: number | null; label: string; state: string };
}

export default function MaintenancePage() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const [openId, setOpenId] = useState<string | null>(null);
  const [cost, setCost] = useState("");
  const [note, setNote] = useState("");

  const { data: tasks = [], isLoading } = useQuery<MaintenanceRow[]>({
    queryKey: ["maintenance-tasks"],
    queryFn: () => apiFetch("/api/recovery/maintenance"),
    enabled: !!me && ["OWNER", "STAFF"].includes(me.role),
  });

  const completeMutation = useMutation({
    mutationFn: (v: { id: string; cost: string; note: string }) =>
      apiFetch(`/api/recovery/maintenance/${v.id}/complete`, {
        method: "POST",
        body: JSON.stringify({
          cost_paise: Math.round((Number(v.cost) || 0) * 100),
          remarks: v.note.trim(),
        }),
      }),
    onSuccess: () => {
      toast.success("Marked as done.");
      setOpenId(null);
      setCost("");
      setNote("");
      qc.invalidateQueries({ queryKey: ["maintenance-tasks"] });
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Failed."),
  });

  const chipVariant = (state: string) => {
    if (state === "overdue") return "destructive";
    if (state === "today" || state === "soon") return "default";
    return "secondary";
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Service</h1>
          <p className="text-sm text-muted-foreground">
            What each car needs next. Mark it done and the next reminder is set for you.
          </p>
        </div>
        <AddServiceReminder />
      </div>

      {isLoading && <p className="text-sm text-muted-foreground">Loading...</p>}
      {!isLoading && tasks.length === 0 && (
        <Card className="rounded-3xl">
          <CardContent className="flex items-center gap-3 py-8 text-sm text-muted-foreground">
            <Wrench className="size-5" />
            No reminders yet. Add one, for example an oil change every 90 days.
          </CardContent>
        </Card>
      )}
      <div className="space-y-3">
        {tasks.map((t) => (
          <Card key={t.id} className="rounded-3xl">
            <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
              <div>
                <p className="font-semibold">
                  {t.vehicle_name} · {t.name}
                </p>
                <p className="text-xs text-muted-foreground">
                  {t.next_due_date ? `Due ${new Date(t.next_due_date).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}` : "By distance"}
                  {t.next_due_km ? ` · at ${t.next_due_km.toLocaleString("en-IN")} km` : ""}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <Badge variant={chipVariant(t.countdown.state)}>{t.countdown.label}</Badge>
                {me && (me.role === "OWNER" || me.role === "STAFF") && (
                  <Button
                    size="sm"
                    variant="outline"
                    className="rounded-full"
                    onClick={() => setOpenId(openId === t.id ? null : t.id)}
                  >
                    Mark done
                  </Button>
                )}
              </div>
              {openId === t.id && (
                <form
                  className="flex w-full flex-wrap items-end gap-3 border-t pt-3"
                  onSubmit={(e) => {
                    e.preventDefault();
                    completeMutation.mutate({ id: t.id, cost, note });
                  }}
                >
                  <label className="space-y-1 text-xs font-medium text-muted-foreground">
                    Cost (₹, optional)
                    <input type="number" min="0" step="0.01" inputMode="decimal" value={cost} onChange={(e) => setCost(e.target.value)} className="block h-10 w-32 rounded-xl border border-input bg-background px-3 text-sm" />
                  </label>
                  <label className="min-w-40 flex-1 space-y-1 text-xs font-medium text-muted-foreground">
                    Note (optional)
                    <input type="text" value={note} maxLength={200} onChange={(e) => setNote(e.target.value)} className="block h-10 w-full rounded-xl border border-input bg-background px-3 text-sm" placeholder="What was done, garage name" />
                  </label>
                  <Button type="submit" size="sm" className="rounded-full" disabled={completeMutation.isPending}>
                    Save as done
                  </Button>
                  <p className="w-full text-xs text-muted-foreground">
                    A cost entered here is saved as a service record and counted in this car&apos;s costs.
                  </p>
                </form>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      <MechanicContactsCard title="Mechanics to call" />
    </div>
  );
}
