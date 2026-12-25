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
import { DemoLiveMap } from "@/components/tracking/demo-live-map";
import {
  InstructorRouteMap,
  type DepotPoint,
  type InstructorMapStop,
} from "@/components/tracking/instructor-route-map";

interface LessonRow {
  id: string;
  learner_name: string;
  instructor_name: string;
  vehicle_name: string;
  pickup_address: string;
  start: string;
  end: string;
  status: string;
}

interface InstructorMapOverview {
  depot: DepotPoint;
  map_source: "today" | "upcoming" | "none";
  map_stops: InstructorMapStop[];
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

function istToday() {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date());
}

function TrackingContent() {
  const { data: me } = useMe();
  const isInstructor = me?.role === "INSTRUCTOR";
  const today = istToday();

  const [sharingId, setSharingId] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const watchRef = useRef<number | null>(null);
  const lastSentRef = useRef<number>(0);

  const lessonsQuery = useQuery<LessonRow[], ApiError>({
    queryKey: ["tracking-lessons", today],
    queryFn: () => apiFetch<LessonRow[]>(`/api/lessons?from=${today}&to=${today}`),
  });

  const instructorMapQuery = useQuery<InstructorMapOverview, ApiError>({
    queryKey: ["instructor-overview"],
    queryFn: () => apiFetch<InstructorMapOverview>("/api/lessons/instructor/overview"),
    enabled: isInstructor,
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
    // Best-effort screen wake lock while sharing GPS
    const wakeLockApi = navigator as Navigator & {
      wakeLock?: { request: (type: "screen") => Promise<unknown> };
    };
    wakeLockApi.wakeLock?.request("screen").catch(() => {});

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

  // Finished and cancelled lessons have no pickup left to follow.
  const lessons = (lessonsQuery.data ?? []).filter((l) => ["SCHEDULED", "ATTENDED"].includes(l.status));
  const mapData = instructorMapQuery.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Live map</h1>
        <p className="text-sm text-muted-foreground">
          {isInstructor
            ? "View your assigned pickup locations and share your live GPS during the lesson window. Keep this screen open while sharing."
            : "See where your instructor's car is. Location is shared only around pickup time and deleted after 24 hours."}
        </p>
      </div>

      {isInstructor ? (
        mapData && (
          <InstructorRouteMap
            depot={mapData.depot}
            stops={mapData.map_stops}
            sourceLabel={
              mapData.map_source === "today"
                ? `Pickups today: ${mapData.map_stops.length}`
                : mapData.map_source === "upcoming"
                ? `Showing ${mapData.map_stops.length} upcoming pickups`
                : "No pickup coordinates assigned yet"
            }
          />
        )
      ) : (
        <>
          {!lessonsQuery.isLoading && lessons.length === 0 && (
            <p className="rounded-2xl bg-muted px-4 py-3 text-sm">
              You have no lesson today. Below is a demo of how the map works on your lesson
              days: you&apos;ll see your own pickup car coming to you.
            </p>
          )}
          <DemoLiveMap />
        </>
      )}

      {lessonsQuery.isLoading ? (
        <Skeleton className="h-32 w-full rounded-3xl" />
      ) : lessons.length === 0 ? (
        isInstructor ? (
          <Card className="rounded-3xl">
            <CardContent className="py-10 text-center text-sm text-muted-foreground">
              No pickups left today.
            </CardContent>
          </Card>
        ) : null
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
                {lesson.pickup_address && (
                  <p className="flex items-center gap-1.5 text-xs text-foreground">
                    <MapPin className="size-3.5 text-brand-olive" />
                    {lesson.pickup_address}
                  </p>
                )}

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
          <CardContent className="space-y-2 text-sm">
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
