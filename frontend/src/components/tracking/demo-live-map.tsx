"use client";

import { useEffect, useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import type { Map as LeafletMap, Marker } from "leaflet";
import "leaflet/dist/leaflet.css";
import { apiFetch } from "@/lib/api";

interface DemoLive {
  simulated: boolean;
  route_name: string;
  lat: number;
  lng: number;
  heading: number;
  next_stop: string;
  destination: string;
  eta_minutes: number;
  speed_kmh: number;
  stops: { name: string; lat: number; lng: number }[];
  instructor: string;
  vehicle: string;
}

const POLL_MS = 2000;

function carIcon(L: typeof import("leaflet"), heading: number) {
  return L.divIcon({
    className: "",
    iconSize: [36, 36],
    iconAnchor: [18, 18],
    html: `<div style="width:36px;height:36px;border-radius:9999px;background:#111;border:3px solid #D7F25C;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 10px rgba(0,0,0,.35)">
      <svg width="16" height="16" viewBox="0 0 24 24" style="transform:rotate(${heading}deg)"><path d="M12 2l7 19-7-4-7 4z" fill="#D7F25C"/></svg></div>`,
  });
}

/**
 * A pretend instructor car driving a Pune pickup route. The server works out
 * where it is from the clock; this asks every 2 seconds and glides the marker
 * between updates so it looks like a live GPS feed.
 */
export function DemoLiveMap() {
  const holder = useRef<HTMLDivElement>(null);
  const mapRef = useRef<LeafletMap | null>(null);
  const carRef = useRef<Marker | null>(null);
  const leafletRef = useRef<typeof import("leaflet") | null>(null);
  const animRef = useRef<number | null>(null);

  const { data, isError } = useQuery<DemoLive>({
    queryKey: ["tracking-demo-live"],
    queryFn: () => apiFetch<DemoLive>("/api/tracking/demo/live"),
    refetchInterval: POLL_MS,
    retry: false,
  });

  // Build the map once we know the route.
  const ready = Boolean(data);
  useEffect(() => {
    if (!ready || !holder.current || mapRef.current || !data) return;
    let cancelled = false;
    import("leaflet").then((L) => {
      if (cancelled || !holder.current) return;
      leafletRef.current = L;
      const map = L.map(holder.current, { zoomControl: true, attributionControl: true });
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "© OpenStreetMap",
      }).addTo(map);
      const line = data.stops.map((s) => [s.lat, s.lng] as [number, number]);
      L.polyline(line, { color: "#6B6B3A", weight: 5, opacity: 0.8, dashArray: "8 8" }).addTo(map);
      data.stops.forEach((s, i) => {
        L.circleMarker([s.lat, s.lng], {
          radius: i === data.stops.length - 1 ? 9 : 6,
          color: "#111",
          weight: 2,
          fillColor: i === data.stops.length - 1 ? "#D7F25C" : "#fff",
          fillOpacity: 1,
        })
          .bindTooltip(s.name)
          .addTo(map);
      });
      map.fitBounds(L.latLngBounds(line).pad(0.25));
      carRef.current = L.marker([data.lat, data.lng], { icon: carIcon(L, data.heading) }).addTo(map);
      mapRef.current = map;
    });
    return () => {
      cancelled = true;
    };
  }, [ready, data]);

  // Glide the car to each new position.
  useEffect(() => {
    const car = carRef.current;
    const L = leafletRef.current;
    if (!data || !car || !L) return;
    const from = car.getLatLng();
    const to = L.latLng(data.lat, data.lng);
    car.setIcon(carIcon(L, data.heading));
    const start = performance.now();
    if (animRef.current) cancelAnimationFrame(animRef.current);
    const step = (t: number) => {
      const k = Math.min(1, (t - start) / POLL_MS);
      car.setLatLng([from.lat + (to.lat - from.lat) * k, from.lng + (to.lng - from.lng) * k]);
      if (k < 1) animRef.current = requestAnimationFrame(step);
    };
    animRef.current = requestAnimationFrame(step);
  }, [data]);

  useEffect(
    () => () => {
      if (animRef.current) cancelAnimationFrame(animRef.current);
      mapRef.current?.remove();
      mapRef.current = null;
    },
    []
  );

  if (isError) return null;

  return (
    <div className="overflow-hidden rounded-3xl border bg-card">
      <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-4">
        <div className="space-y-0.5">
          <p className="flex items-center gap-2 text-sm font-semibold">
            <span className="relative flex size-2.5">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-green-500 opacity-75" />
              <span className="relative inline-flex size-2.5 rounded-full bg-green-600" />
            </span>
            Live · your instructor is on the way
          </p>
          <p className="text-xs text-muted-foreground">
            {data ? `${data.instructor} · ${data.vehicle} · next stop ${data.next_stop}` : "Finding the car..."}
          </p>
        </div>
        {data && (
          <span className="rounded-full bg-accent px-3 py-1 text-sm font-semibold text-accent-foreground">
            {data.eta_minutes <= 0 ? "Arrived" : `Reaches ${data.destination} in ~${data.eta_minutes} min`}
          </span>
        )}
      </div>
      <div ref={holder} className="relative z-0 isolate h-80 w-full bg-muted" />
      <p className="px-5 py-2 text-[11px] text-muted-foreground">
        Demo: this car is simulated, updating every 2 seconds.
      </p>
    </div>
  );
}
