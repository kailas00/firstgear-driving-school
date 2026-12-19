"use client";

import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { MapPin, Navigation } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

interface LessonRow {
  id: string;
  learner_name: string;
  instructor_name: string;
  vehicle_name: string;
  start: string;
  end: string;
  status: string;
}

interface LatestPing {
  lesson_id: string;
  lat: number;
  lng: number;
  recorded_at: string;
  pickup_lat: number | null;
  pickup_lng: number | null;
  eta_minutes: number | null;
}

function TrackingContent() {
  const { data: me } = useMe();
  const isInstructor = me?.role === "INSTRUCTOR";
  const today = new Date().toISOString().slice(0, 10);

  const [sharingId, setSharingId] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const watchRef = useRef<number | null>(null);
  const lastSentRef = useRef<number>(0);

  const lessonsQuery = useQuery<LessonRow[], ApiError>({
    queryKey: ["tracking-lessons", today],
    queryFn: () => apiFetch<LessonRow[]>(`/api/lessons?from=${today}&to=${today}`),
  });

  const latestQuery = useQuery<LatestPing, ApiError>({
    queryKey: ["tracking-latest", selectedId],
    queryFn: () => apiFetch<LatestPing>(`/api/tracking/lessons/${selectedId}/latest`),
    enabled: Boolean(selectedId && !isInstructor),
    refetchInterval: 10000,
    retry: false,
  });

  useEffect(() => {
    if (!sharingId) {
      if (watchRef.current !== null) {
        navigator.geolocation?.clearWatch(watchRef.current);
        watchRef.current = null;
      }
      return;
    }
    if (!navigator.geolocation) {
      toast.error("Geolocation is not supported in this browser.");
      return;
    }
    watchRef.current = navigator.geolocation.watchPosition(
      (pos) => {
        const now = Date.now();
        if (now - lastSentRef.current < 15000) return;
        lastSentRef.current = now;
        apiFetch(`/api/tracking/lessons/${sharingId}/ping`, {
          method: "POST",
          body: JSON.stringify({
            lat: pos.coords.latitude.toFixed(6),
            lng: pos.coords.longitude.toFixed(6),
            accuracy_m: pos.coords.accuracy,
          }),
        }).catch((err: ApiError) => toast.error(err.message));
      },
      () => toast.error("Unable to read GPS location."),
      { enableHighAccuracy: true }
    );
    return () => {
      if (watchRef.current !== null) {
        navigator.geolocation?.clearWatch(watchRef.current);
        watchRef.current = null;
      }
    };
  }, [sharingId]);

  const lessons = lessonsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand-olive">
          Pickup window · 30m before start
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">Live pickup tracking</h1>
        <p className="text-sm text-muted-foreground">
          Location is shared only during the pickup window and purged after 24 hours.
        </p>
      </div>

      {lessonsQuery.isLoading ? (
        <Skeleton className="h-32 w-full rounded-3xl" />
      ) : lessons.length === 0 ? (
        <Card className="rounded-3xl">
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            No lessons scheduled today.
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {lessons.map((lesson) => (
            <Card key={lesson.id} className="rounded-3xl">
              <CardHeader className="pb-2">
                <CardTitle className="text-base">
                  {lesson.learner_name} · {lesson.vehicle_name}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <p className="text-xs text-muted-foreground tabular-nums">
                  {new Date(lesson.start).toLocaleTimeString("en-IN", {
                    hour: "2-digit",
                    minute: "2-digit",
                  })}{" "}
                  –{" "}
                  {new Date(lesson.end).toLocaleTimeString("en-IN", {
                    hour: "2-digit",
                    minute: "2-digit",
                  })}{" "}
                  · {lesson.instructor_name}
                </p>

                {isInstructor ? (
                  <Button
                    size="sm"
                    variant={sharingId === lesson.id ? "destructive" : "default"}
                    className="rounded-full"
                    onClick={() =>
                      setSharingId(sharingId === lesson.id ? null : lesson.id)
                    }
                  >
                    <Navigation className="size-3.5" />
                    <span>
                      {sharingId === lesson.id
                        ? "Stop sharing location"
                        : "Share live location"}
                    </span>
                  </Button>
                ) : (
                  <Button
                    size="sm"
                    variant="outline"
                    className="rounded-full"
                    onClick={() => setSelectedId(lesson.id)}
                  >
                    <MapPin className="size-3.5" />
                    <span>Track pickup</span>
                  </Button>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {selectedId && !isInstructor && (
        <Card className="rounded-3xl">
          <CardContent className="space-y-2 pt-6 text-sm">
            {latestQuery.isLoading ? (
              <p className="text-muted-foreground">Fetching latest location...</p>
            ) : latestQuery.isError || !latestQuery.data ? (
              <p className="text-muted-foreground">
                {latestQuery.error?.message ?? "No live location available right now."}
              </p>
            ) : (
              <>
                <div className="flex flex-wrap items-center gap-3">
                  <span className="rounded-full bg-accent px-3 py-1 text-sm font-semibold text-accent-foreground">
                    {latestQuery.data.eta_minutes !== null
                      ? `Arriving in ~${latestQuery.data.eta_minutes} min`
                      : "Live location active"}
                  </span>
                  <span className="text-xs text-muted-foreground tabular-nums">
                    {latestQuery.data.lat.toFixed(5)}, {latestQuery.data.lng.toFixed(5)}
                  </span>
                </div>
                <a
                  href={`https://www.openstreetmap.org/?mlat=${latestQuery.data.lat}&mlon=${latestQuery.data.lng}#map=15/${latestQuery.data.lat}/${latestQuery.data.lng}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex text-xs font-medium text-brand-olive hover:underline"
                >
                  Open in OpenStreetMap
                </a>
              </>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

export default function TrackingPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "INSTRUCTOR", "LEARNER", "PARENT"]}>
      <TrackingContent />
    </RequireRole>
  );
}
