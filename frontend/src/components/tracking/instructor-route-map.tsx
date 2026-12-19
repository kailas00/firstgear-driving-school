"use client";

import { useEffect, useRef } from "react";
import type { Map as LeafletMap, Marker, Polyline } from "leaflet";
import "leaflet/dist/leaflet.css";
import { ExternalLink, MapPin } from "lucide-react";

export interface InstructorMapStop {
  order: number;
  lesson_id: string;
  learner_name: string;
  kind: string;
  status: string;
  start: string;
  vehicle_name: string;
  vehicle_registration: string;
  pickup_address: string;
  pickup_mode: string;
  lat: number;
  lng: number;
}

export interface DepotPoint {
  name: string;
  lat: number;
  lng: number;
}

function pinIcon(L: typeof import("leaflet"), label: string, isDepot: boolean, active: boolean) {
  const bg = isDepot ? "#111111" : active ? "#D6F24C" : "#3F5A0E";
  const fg = isDepot ? "#D6F24C" : active ? "#111111" : "#FFFFFF";
  const size = active ? 32 : 26;
  return L.divIcon({
    className: "",
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    html: `<div style="width:${size}px;height:${size}px;border-radius:9999px;background:${bg};color:${fg};border:2px solid #111111;font:700 12px/${size - 4}px system-ui;text-align:center;box-shadow:0 2px 6px rgba(0,0,0,.28)">${label}</div>`,
  });
}

/** Build a safe DOM popup (never pass raw user text as HTML strings to Leaflet). */
function buildPopup(stop: InstructorMapStop) {
  const wrap = document.createElement("div");
  wrap.style.fontFamily = "system-ui, sans-serif";
  wrap.style.fontSize = "12px";
  wrap.style.lineHeight = "1.4";

  const title = document.createElement("div");
  title.style.fontWeight = "700";
  title.textContent = `${stop.order}. ${stop.learner_name}`;
  wrap.appendChild(title);

  const time = document.createElement("div");
  time.textContent = `${new Date(stop.start).toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
  })} · ${stop.vehicle_name}`;
  wrap.appendChild(time);

  const addr = document.createElement("div");
  addr.style.color = "#5E5D57";
  addr.textContent = stop.pickup_address;
  wrap.appendChild(addr);

  const nav = document.createElement("a");
  nav.href = `https://www.google.com/maps/dir/?api=1&destination=${stop.lat},${stop.lng}`;
  nav.target = "_blank";
  nav.rel = "noopener noreferrer";
  nav.style.display = "inline-block";
  nav.style.marginTop = "4px";
  nav.style.fontWeight = "600";
  nav.style.color = "#3F5A0E";
  nav.textContent = "Open directions";
  wrap.appendChild(nav);

  return wrap;
}

export function InstructorRouteMap({
  depot,
  stops,
  sourceLabel,
  activeLessonId,
  onSelectStop,
}: {
  depot: DepotPoint;
  stops: InstructorMapStop[];
  sourceLabel: string;
  activeLessonId?: string | null;
  onSelectStop?: (lessonId: string) => void;
}) {
  const holder = useRef<HTMLDivElement>(null);
  const mapRef = useRef<LeafletMap | null>(null);
  const markersRef = useRef<Marker[]>([]);
  const linesRef = useRef<Polyline[]>([]);

  useEffect(() => {
    if (!holder.current) return;
    let cancelled = false;
    import("leaflet").then((L) => {
      if (cancelled || !holder.current) return;
      if (!mapRef.current) {
        mapRef.current = L.map(holder.current, {
          zoomControl: true,
          attributionControl: true,
        });
        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
          maxZoom: 19,
          attribution: "© OpenStreetMap",
        }).addTo(mapRef.current);
      }
      const map = mapRef.current;

      markersRef.current.forEach((m) => m.remove());
      linesRef.current.forEach((l) => l.remove());
      markersRef.current = [];
      linesRef.current = [];

      const pts: [number, number][] = [
        [depot.lat, depot.lng],
        ...stops.map((s) => [s.lat, s.lng] as [number, number]),
      ];

      if (pts.length > 1) {
        const halo = L.polyline(pts, { color: "#FFFFFF", weight: 8, opacity: 0.9 }).addTo(map);
        const line = L.polyline(pts, {
          color: "#3F5A0E",
          weight: 4,
          opacity: 0.9,
          dashArray: "6 6",
        }).addTo(map);
        linesRef.current.push(halo, line);
      }

      const depotLabel = document.createElement("span");
      depotLabel.textContent = depot.name;
      const depotMarker = L.marker([depot.lat, depot.lng], {
        icon: pinIcon(L, "S", true, false),
      })
        .bindTooltip(depotLabel)
        .addTo(map);
      markersRef.current.push(depotMarker);

      for (const stop of stops) {
        const active = stop.lesson_id === activeLessonId;
        const marker = L.marker([stop.lat, stop.lng], {
          icon: pinIcon(L, String(stop.order), false, active),
          zIndexOffset: active ? 500 : 100,
        })
          .bindPopup(buildPopup(stop))
          .addTo(map);
        marker.on("click", () => onSelectStop?.(stop.lesson_id));
        markersRef.current.push(marker);
      }

      if (pts.length > 1) {
        map.fitBounds(L.latLngBounds(pts).pad(0.18));
      } else {
        map.setView([depot.lat, depot.lng], 13);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [depot, stops, activeLessonId, onSelectStop]);

  useEffect(
    () => () => {
      mapRef.current?.remove();
      mapRef.current = null;
    },
    []
  );

  return (
    <div className="overflow-hidden rounded-3xl border bg-card">
      <div className="flex flex-wrap items-center justify-between gap-2 px-5 py-4">
        <div className="space-y-0.5">
          <h2 className="flex items-center gap-2 text-base font-semibold">
            <MapPin className="size-4 text-brand-olive" />
            Pickup route map
          </h2>
          <p className="text-xs text-muted-foreground">{sourceLabel}</p>
        </div>
        {stops.length > 0 && (
          <a
            href={`https://www.google.com/maps/dir/?api=1&origin=${depot.lat},${depot.lng}&destination=${stops[stops.length - 1].lat},${stops[stops.length - 1].lng}&waypoints=${stops
              .slice(0, -1)
              .map((s) => `${s.lat},${s.lng}`)
              .join("|")}`}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-full border border-input px-3.5 py-1.5 text-xs font-medium hover:bg-muted"
          >
            Open full route
            <ExternalLink className="size-3.5" />
          </a>
        )}
      </div>
      <div ref={holder} className="relative z-0 isolate h-80 w-full bg-muted sm:h-96" />
      <p className="px-5 py-2 text-xs text-muted-foreground">
        <strong>S</strong> is the school depot. Numbered pins show your assigned pickups in time order.
      </p>
    </div>
  );
}
