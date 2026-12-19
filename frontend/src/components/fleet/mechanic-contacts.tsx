"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Phone, Plus, Trash2, Wrench } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface MechanicContact {
  id: string;
  name: string;
  phone: string;
  specialty: string;
  workshop: string;
}

export function MechanicContactsCard({ title = "Mechanic contacts" }: { title?: string }) {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const canManage = me?.role === "OWNER" || me?.role === "STAFF";
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [specialty, setSpecialty] = useState("");
  const [workshop, setWorkshop] = useState("");

  const { data: mechanics = [] } = useQuery<MechanicContact[], ApiError>({
    queryKey: ["fleet-mechanics"],
    queryFn: async () => {
      const res = await apiFetch<MechanicContact[] | { results: MechanicContact[] }>(
        "/api/fleet/mechanics"
      );
      return Array.isArray(res) ? res : res.results;
    },
    enabled: Boolean(me && ["OWNER", "STAFF", "INSTRUCTOR"].includes(me.role)),
  });

  const addMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/fleet/mechanics", {
        method: "POST",
        body: JSON.stringify({ name, phone, specialty, workshop }),
      }),
    onSuccess: () => {
      toast.success("Mechanic contact added.");
      setName("");
      setPhone("");
      setSpecialty("");
      setWorkshop("");
      qc.invalidateQueries({ queryKey: ["fleet-mechanics"] });
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const removeMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/api/fleet/mechanics/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      toast.success("Mechanic removed.");
      qc.invalidateQueries({ queryKey: ["fleet-mechanics"] });
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  return (
    <Card className="rounded-3xl">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-lg">
          <Wrench className="size-4 text-brand-olive" />
          {title}
        </CardTitle>
        <CardDescription>
          {canManage
            ? "Staff contact mechanics for annual and scheduled maintenance. Instructors can call them directly during breakdowns."
            : "Call a mechanic directly during a roadside breakdown."}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {mechanics.length === 0 ? (
          <p className="text-sm text-muted-foreground">No mechanic contacts saved yet.</p>
        ) : (
          <div className="divide-y rounded-2xl border">
            {mechanics.map((m) => (
              <div
                key={m.id}
                className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-sm"
              >
                <div>
                  <p className="font-medium">{m.name}</p>
                  <p className="text-xs text-muted-foreground">
                    {[m.specialty, m.workshop].filter(Boolean).join(" · ") || "General mechanic"} ·{" "}
                    {m.phone}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <a
                    href={`tel:${m.phone}`}
                    className="inline-flex h-9 items-center gap-1.5 rounded-full bg-primary px-4 text-xs font-semibold text-primary-foreground hover:opacity-90"
                  >
                    <Phone className="size-3.5" />
                    Call
                  </a>
                  {canManage && (
                    <Button
                      size="icon-sm"
                      variant="ghost"
                      onClick={() => removeMutation.mutate(m.id)}
                      aria-label={`Remove ${m.name}`}
                    >
                      <Trash2 className="size-4 text-destructive" />
                    </Button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {canManage && (
          <form
            className="grid gap-3 border-t pt-4 sm:grid-cols-2 lg:grid-cols-4"
            onSubmit={(e) => {
              e.preventDefault();
              addMutation.mutate();
            }}
          >
            <div className="space-y-1">
              <Label htmlFor="m-name">Name</Label>
              <Input
                id="m-name"
                required
                placeholder="Suresh Shinde"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="rounded-xl"
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="m-phone">Phone</Label>
              <Input
                id="m-phone"
                required
                placeholder="+91 98..."
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="rounded-xl"
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="m-spec">Specialty</Label>
              <Input
                id="m-spec"
                placeholder="Dual-control cars"
                value={specialty}
                onChange={(e) => setSpecialty(e.target.value)}
                className="rounded-xl"
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="m-shop">Workshop</Label>
              <Input
                id="m-shop"
                placeholder="Kothrud Garage"
                value={workshop}
                onChange={(e) => setWorkshop(e.target.value)}
                className="rounded-xl"
              />
            </div>
            <div className="sm:col-span-2 lg:col-span-4">
              <Button type="submit" size="sm" className="rounded-full" disabled={addMutation.isPending}>
                <Plus className="size-3.5" />
                Add mechanic contact
              </Button>
            </div>
          </form>
        )}
      </CardContent>
    </Card>
  );
}
