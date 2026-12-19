"use client";

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { MapPin } from "lucide-react";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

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

export default function PickupChoicePage() {
  const [selectedStop, setSelectedStop] = useState<string>("");

  const { data: routes = [] } = useQuery<RouteRow[]>({
    queryKey: ["tracking-routes"],
    queryFn: () => apiFetch("/api/tracking/routes"),
  });

  const saveMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      apiFetch("/api/learners/me/pickup", {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => toast.success("Pickup preference saved."),
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Could not save pickup."),
  });

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">
          Pickup preference
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">Choose where we pick you up</h1>
        <p className="text-sm text-muted-foreground">
          Use your saved home address or pick a named stop along one of our Pune routes.
        </p>
      </div>

      <Card className="rounded-3xl">
        <CardContent className="flex flex-wrap items-center justify-between gap-4 py-5">
          <div>
            <p className="font-semibold">Use my home address</p>
            <p className="text-xs text-muted-foreground">
              The instructor navigates directly to your saved home coordinates.
            </p>
          </div>
          <Button
            variant="outline"
            className="rounded-full"
            disabled={saveMutation.isPending}
            onClick={() => saveMutation.mutate({ mode: "HOME" })}
          >
            Use my home
          </Button>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        {routes.map((route) => (
          <Card key={route.id} className="rounded-3xl">
            <CardHeader>
              <CardTitle className="text-base">
                {route.name} ({route.shift})
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {route.stops.map((stop) => (
                <label
                  key={stop.id}
                  className="flex cursor-pointer items-center justify-between rounded-2xl border p-3 text-sm"
                >
                  <div className="flex items-center gap-2">
                    <input
                      type="radio"
                      name="stop"
                      checked={selectedStop === stop.id}
                      onChange={() => setSelectedStop(stop.id)}
                    />
                    <MapPin className="size-4 text-brand-olive" />
                    <span>
                      {stop.order + 1}. {stop.name}
                    </span>
                  </div>
                  <span className="text-xs text-muted-foreground tabular-nums">
                    +{stop.minutes_from_start}m
                  </span>
                </label>
              ))}
            </CardContent>
          </Card>
        ))}
      </div>

      <Button
        className="rounded-full"
        disabled={!selectedStop || saveMutation.isPending}
        onClick={() => saveMutation.mutate({ mode: "STOP", stop_id: selectedStop })}
      >
        Save selected stop
      </Button>
    </div>
  );
}
