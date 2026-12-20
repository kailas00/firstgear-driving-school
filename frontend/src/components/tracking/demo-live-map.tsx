"use client";

import { useEffect, useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import type { CircleMarker, Map as LeafletMap, Marker } from "leaflet";
import "leaflet/dist/leaflet.css";
import { apiFetch } from "@/lib/api";

interface DemoLive {
  simulated: boolean;
  road_route: boolean;
  route_name: string;
  lat: number;
  lng: number;
  heading: number;
  next_stop: string;
  next_stop_index: number;
  eta_minutes: number;
  round_km: number;
  speed_kmh: number;
  stops: { name: string; lat: number; lng: number; order: number }[];
  instructor: string;
  vehicle: string;
  path?: [number, number][];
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

function stopIcon(L: typeof import("leaflet"), label: string, school: boolean) {
  const bg = school ? "#111" : "#fff";
  const fg = school ? "#D7F25C" : "#111";
  return L.divIcon({
    className: "",
    iconSize: [24, 24],
    iconAnchor: [12, 12],
    html: `<div style="width:24px;height:24px;border-radius:9999px;background:${bg};color:${fg};border:2px solid #111;font:600 11px/20px system-ui;text-align:center">${label}</div>`,
  });
}

/** Plain text for a tooltip: Leaflet treats strings as HTML, so never pass it one. */
function textNode(text: string) {
  const el = document.createElement("span");
  el.textContent = text;
  return el;
}

/** Flat-earth distance in km; plenty accurate within one city. */
function km(a: [number, number], b: [number, number]) {
  const dy = (b[0] - a[0]) * 111.32;
  const dx = (b[1] - a[1]) * 111.32 * Math.cos((a[0] * Math.PI) / 180);
  return Math.hypot(dx, dy);
}

/** The road path with running distances, so the car can be placed by distance along it. */
class Track {
  cum: number[] = [0];
  constructor(public pts: [number, number][]) {
    for (let i = 1; i < pts.length; i++)
      this.cum.push(this.cum[i - 1] + km(pts[i - 1], pts[i]));
  }
  get total() {
    return this.cum[this.cum.length - 1] || 1e-9;
  }
  /** Distance along the road of the vertex nearest to p. */
  locate(p: [number, number]) {
    let best = 0;
    let bestD = Infinity;
    for (let i = 0; i < this.pts.length; i++) {
      const d = km(p, this.pts[i]);
      if (d < bestD) {
        bestD = d;
        best = i;
      }
    }
    return this.cum[best];
  }
  at(dist: number): [number, number] {
    const d = ((dist % this.total) + this.total) % this.total;
    let i = 1;
    while (i < this.cum.length - 1 && this.cum[i] < d) i++;
    const seg = this.cum[i] - this.cum[i - 1] || 1e-9;
    const f = (d - this.cum[i - 1]) / seg;
    const a = this.pts[i - 1];
    const b = this.pts[i];
    return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  }
}

/**
 * A pretend instructor car doing today's pickup round. The server plans the
 * shortest round on real roads and works out where the car is from the clock;
 * this asks every 2 seconds and glides the car along the road between updates.
 */
export function DemoLiveMap() {
  const holder = useRef<HTMLDivElement>(null);
  const mapRef = useRef<LeafletMap | null>(null);
  const carRef = useRef<Marker | null>(null);
  const stopRefs = useRef<Marker[]>([]);
  const leafletRef = useRef<typeof import("leaflet") | null>(null);
  const trackRef = useRef<Track | null>(null);
  const distRef = useRef<number | null>(null);
  const animRef = useRef<number | null>(null);
  const halo = useRef<CircleMarker | null>(null);

  // The road path is big, so fetch it once; then poll only the car.
  const plan = useQuery<DemoLive>({
    queryKey: ["tracking-demo-live", "full"],
    queryFn: () => apiFetch<DemoLive>("/api/tracking/demo/live?full=1"),
    staleTime: Infinity,
    retry: false,
  });
  const { data, isError } = useQuery<DemoLive>({
    queryKey: ["tracking-demo-live"],
    queryFn: () => apiFetch<DemoLive>("/api/tracking/demo/live"),
    refetchInterval: POLL_MS,
    retry: false,
    enabled: plan.isSuccess,
  });

  // Build the map once we have the planned round.
  const full = plan.data;
  useEffect(() => {
    if (!full || !holder.current || mapRef.current) return;
    let cancelled = false;
    import("leaflet").then((L) => {
      if (cancelled || !holder.current) return;
      leafletRef.current = L;
      const map = L.map(holder.current, {
        zoomControl: true,
        attributionControl: true,
      });
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "© OpenStreetMap",
      }).addTo(map);
      const pts =
        full.path ?? full.stops.map((s) => [s.lat, s.lng] as [number, number]);
      trackRef.current = new Track(pts);
      L.polyline(pts, { color: "#FFFFFF", weight: 9, opacity: 0.9 }).addTo(map);
      L.polyline(pts, {
        color: "#3F5A0E",
        weight: 5,
        opacity: 0.9,
        dashArray: full.road_route ? undefined : "8 8",
      }).addTo(map);
      stopRefs.current = full.stops.map((s, i) =>
        L.marker([s.lat, s.lng], {
          icon: stopIcon(L, i === 0 ? "S" : String(i), i === 0),
        })
          .bindTooltip(textNode(i === 0 ? s.name : `${i}. ${s.name}`))
          .addTo(map),
      );
      map.fitBounds(L.latLngBounds(pts).pad(0.08));
      carRef.current = L.marker([full.lat, full.lng], {
        icon: carIcon(L, full.heading),
        zIndexOffset: 1000,
      }).addTo(map);
      distRef.current = trackRef.current.locate([full.lat, full.lng]);
      mapRef.current = map;
    });
    return () => {
      cancelled = true;
    };
  }, [full]);

  // Glide the car along the road to each new position, and ring the next stop.
  useEffect(() => {
    const car = carRef.current;
    const L = leafletRef.current;
    const track = trackRef.current;
    if (!data || !car || !L || !track) return;
    car.setIcon(carIcon(L, data.heading));

    const next = full?.stops[data.next_stop_index];
    if (next && mapRef.current) {
      halo.current?.remove();
      halo.current = L.circleMarker([next.lat, next.lng], {
        radius: 17,
        color: "#D7F25C",
        weight: 4,
        fillOpacity: 0,
      }).addTo(mapRef.current);
    }

    const from = distRef.current ?? track.locate([data.lat, data.lng]);
    let to = track.locate([data.lat, data.lng]);
    if (to < from - track.total / 2) to += track.total; // wrapped past the school
    if (to < from || to - from > track.total / 4) {
      // Out of step (tab was hidden, or the round restarted): jump straight there.
      distRef.current = to % track.total;
      car.setLatLng(track.at(distRef.current));
      return;
    }
    const start = performance.now();
    if (animRef.current) cancelAnimationFrame(animRef.current);
    const step = (t: number) => {
      const k = Math.min(1, (t - start) / POLL_MS);
      const d = from + (to - from) * k;
      distRef.current = d % track.total;
      car.setLatLng(track.at(d));
      if (k < 1) animRef.current = requestAnimationFrame(step);
    };
    animRef.current = requestAnimationFrame(step);
  }, [data, full]);

  useEffect(
    () => () => {
      if (animRef.current) cancelAnimationFrame(animRef.current);
      mapRef.current?.remove();
      mapRef.current = null;
    },
    [],
  );

  if (isError || plan.isError) return null;
  const live = data ?? full;
  const pickups = (full?.stops.length ?? 1) - 1;

  return (
    <div className="overflow-hidden rounded-3xl border bg-card">
      <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-4">
        <div className="space-y-0.5">
          <p className="flex items-center gap-2 text-sm font-semibold">
            <span className="relative flex size-2.5">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-green-500 opacity-75" />
              <span className="relative inline-flex size-2.5 rounded-full bg-green-600" />
            </span>
            Live · today&apos;s pickup round
          </p>
          <p className="text-xs text-muted-foreground">
            {live
              ? `${live.instructor} · ${live.vehicle} · ${pickups} pickups · ${live.round_km} km round`
              : "Finding the car..."}
          </p>
        </div>
        {live && (
          <span className="rounded-full bg-accent px-3 py-1 text-sm font-semibold text-accent-foreground">
            {live.eta_minutes <= 0
              ? `At ${live.next_stop}`
              : `Next: ${live.next_stop} in ~${live.eta_minutes} min`}
          </span>
        )}
      </div>
      <div ref={holder} className="relative z-0 isolate h-96 w-full bg-muted" />
      {full?.road_route === false && (
        <p className="mx-5 mb-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900">
          Road route could not load. Showing straight lines between stops. Try again later.
        </p>
      )}
      <p className="px-5 py-2 text-[11px] text-muted-foreground">
        Demo car on real roads. Numbers show the order of pickups, planned as the shortest round from the school (S) and back. It drives at normal city speed, about 25 km/h.
      </p>
    </div>
  );
}
