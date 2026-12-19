"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface Stop {
  id: string;
  name: string;
  lat: number;
  lng: number;
  order: number;
  minutes_from_start: number;
}

interface RouteRow {
  id: string;
  name: string;
  shift: string;
  stops: Stop[];
}

export default function TrackingRoutesPage() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [shift, setShift] = useState("MORNING");
  const [stopName, setStopName] = useState("");
  const [lat, setLat] = useState("18.5074");
  const [lng, setLng] = useState("73.8077");

  const { data: routes = [] } = useQuery<RouteRow[]>({
    queryKey: ["tracking-routes"],
    queryFn: () => apiFetch("/api/tracking/routes"),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/tracking/routes", {
        method: "POST",
        body: JSON.stringify({
          name,
          shift,
          stops: [{ name: stopName || "Start Stop", lat: Number(lat), lng: Number(lng), order: 0 }],
        }),
      }),
    onSuccess: () => {
      toast.success("Route saved.");
      setName("");
      setStopName("");
      qc.invalidateQueries({ queryKey: ["tracking-routes"] });
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Could not save route."),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/tracking/routes/${id}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["tracking-routes"] }),
  });

  const canEdit = me && (me.role === "OWNER" || me.role === "STAFF");

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">
          Pickup routes
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">Routes & stops</h1>
        <p className="text-sm text-muted-foreground">
          Manage Pune pickup routes and numbered stops. A web page cannot track location in the background; keep the instructor screen open while sharing.
        </p>
      </div>

      {canEdit && (
        <Card className="rounded-3xl">
          <CardHeader>
            <CardTitle className="text-lg">Add route</CardTitle>
          </CardHeader>
          <CardContent>
            <form
              className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5"
              onSubmit={(e) => {
                e.preventDefault();
                createMutation.mutate();
              }}
            >
              <div className="space-y-1.5">
                <Label>Route name</Label>
                <Input required value={name} onChange={(e) => setName(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label>Shift</Label>
                <select
                  className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                  value={shift}
                  onChange={(e) => setShift(e.target.value)}
                >
                  <option value="MORNING">Morning</option>
                  <option value="EVENING">Evening</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <Label>First stop</Label>
                <Input required value={stopName} onChange={(e) => setStopName(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label>Latitude</Label>
                <Input required value={lat} onChange={(e) => setLat(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label>Longitude</Label>
                <Input required value={lng} onChange={(e) => setLng(e.target.value)} />
              </div>
              <div className="sm:col-span-2 lg:col-span-5">
                <Button type="submit" className="rounded-full" disabled={createMutation.isPending}>
                  Save route
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {routes.map((r) => (
          <Card key={r.id} className="rounded-3xl">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-base">{r.name}</CardTitle>
              <div className="flex items-center gap-2">
                <Badge variant="secondary">{r.shift}</Badge>
                {canEdit && (
                  <Button
                    size="icon-sm"
                    variant="ghost"
                    onClick={() => deleteMutation.mutate(r.id)}
                    aria-label="Deactivate route"
                  >
                    <Trash2 className="size-4 text-destructive" />
                  </Button>
                )}
              </div>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              {r.stops.map((s) => (
                <div key={s.id} className="flex items-center justify-between border-t pt-2">
                  <span>
                    {s.order + 1}. {s.name} ({s.lat.toFixed(4)}, {s.lng.toFixed(4)})
                  </span>
                  <a
                    href={`https://www.google.com/maps/dir/?api=1&destination=${s.lat},${s.lng}`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs underline"
                  >
                    Navigate
                    <ExternalLink className="size-3" />
                  </a>
                </div>
              ))}
            </CardContent>
          </Card>
        ))}
      </div>
      <p className="text-xs text-muted-foreground">
        Map links open OpenStreetMap / Google Maps directions. Attribution: © OpenStreetMap contributors.
      </p>
    </div>
  );
}
