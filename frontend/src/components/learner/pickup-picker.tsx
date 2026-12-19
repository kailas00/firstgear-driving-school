"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { Map as LeafletMap, Marker } from "leaflet";
import "leaflet/dist/leaflet.css";
import { Crosshair, MapPin, Search } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { Button } from "@/components/ui/button";

interface Pickup {
  mode: "HOME" | "STOP";
  stop_id: string | null;
  stop_name: string;
  pickup_address: string;
  lat: number | null;
  lng: number | null;
}

interface RouteRow {
  id: string;
  name: string;
  stops: { id: string; name: string; order: number }[];
}

interface Hit {
  display_name: string;
  lat: string;
  lon: string;
}

const PUNE: [number, number] = [18.5204, 73.8567];
// Pune area, same limits the server enforces.
const BOX = { latMin: 17.9, latMax: 19.1, lngMin: 73.3, lngMax: 74.5 };
const inArea = (lat: number, lng: number) =>
  lat >= BOX.latMin && lat <= BOX.latMax && lng >= BOX.lngMin && lng <= BOX.lngMax;

/**
 * Where should the car pick this learner up? Drop a pin (or search / use current location),
 * or choose one of the school's pickup stops. The saved point is what the pickup round
 * and the shortest-route planning use.
 *
 * Learners leave `learnerId` out; staff pass the learner they are editing.
 */
export function PickupPicker({ learnerId }: { learnerId?: string }) {
  const q = learnerId ? `?learner_id=${learnerId}` : "";
  const current = useQuery<Pickup>({
    queryKey: ["pickup", learnerId ?? "me"],
    queryFn: () => apiFetch<Pickup>(`/api/learners/me/pickup${q}`),
  });
  if (!current.data) {
    return <div className="h-40 animate-pulse rounded-3xl bg-muted" aria-label="Loading" />;
  }
  return <PickupForm learnerId={learnerId} current={current.data} />;
}

function PickupForm({ learnerId, current: saved }: { learnerId?: string; current: Pickup }) {
  const qc = useQueryClient();
  const current = { data: saved };
  const routes = useQuery<RouteRow[]>({
    queryKey: ["tracking-routes"],
    queryFn: () => apiFetch<RouteRow[]>("/api/tracking/routes"),
  });

  const [tab, setTab] = useState<"pin" | "stop">(saved.mode === "STOP" && saved.stop_id ? "stop" : "pin");
  const [pin, setPin] = useState<{ lat: number; lng: number } | null>(
    saved.lat !== null && saved.lng !== null ? { lat: saved.lat, lng: saved.lng } : null
  );
  const [address, setAddress] = useState(saved.pickup_address ?? "");
  const [stopId, setStopId] = useState(saved.mode === "STOP" && saved.stop_id ? saved.stop_id : "");
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<Hit[]>([]);
  const [searching, setSearching] = useState(false);

  const mapEl = useRef<HTMLDivElement>(null);
  const map = useRef<LeafletMap | null>(null);
  const marker = useRef<Marker | null>(null);
  const lib = useRef<typeof import("leaflet") | null>(null);

  const place = useCallback((lat: number, lng: number, pan = true) => {
    const L = lib.current;
    if (!L || !map.current) return;
    if (!marker.current) {
      marker.current = L.marker([lat, lng], { draggable: true }).addTo(map.current);
      marker.current.on("dragend", () => {
        const p = marker.current!.getLatLng();
        setPin({ lat: p.lat, lng: p.lng });
      });
    } else {
      marker.current.setLatLng([lat, lng]);
    }
    if (pan) map.current.setView([lat, lng], Math.max(map.current.getZoom(), 15));
  }, []);

  // Build the map once the pin tab is showing.
  useEffect(() => {
    if (tab !== "pin" || !mapEl.current || map.current) return;
    let cancelled = false;
    import("leaflet").then((L) => {
      if (cancelled || !mapEl.current || map.current) return;
      lib.current = L;
      const start: [number, number] = pin ? [pin.lat, pin.lng] : PUNE;
      const m = L.map(mapEl.current, { scrollWheelZoom: false }).setView(start, pin ? 16 : 12);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "© OpenStreetMap",
      }).addTo(m);
      m.on("click", (e) => {
        setPin({ lat: e.latlng.lat, lng: e.latlng.lng });
        place(e.latlng.lat, e.latlng.lng, false);
      });
      map.current = m;
      if (pin) place(pin.lat, pin.lng, false);
    });
    return () => {
      cancelled = true;
    };
  }, [tab, pin, place]);

  // Tear the map down when the tab is hidden or the component goes away.
  useEffect(() => {
    if (tab === "pin") return;
    map.current?.remove();
    map.current = null;
    marker.current = null;
  }, [tab]);
  useEffect(
    () => () => {
      map.current?.remove();
      map.current = null;
      marker.current = null;
    },
    []
  );

  async function search() {
    const text = query.trim();
    if (text.length < 3) return;
    setSearching(true);
    try {
      const url =
        "https://nominatim.openstreetmap.org/search?format=json&limit=5&countrycodes=in" +
        `&viewbox=${BOX.lngMin},${BOX.latMax},${BOX.lngMax},${BOX.latMin}&bounded=1&q=${encodeURIComponent(
          text + " Pune"
        )}`;
      const res = await fetch(url, { headers: { Accept: "application/json" } });
      const data = (await res.json()) as Hit[];
      setHits(data);
      if (data.length === 0) toast.info("Nothing found. Try a landmark, or tap the map.");
    } catch {
      toast.error("Search isn't working right now. Tap the map to drop the pin instead.");
    } finally {
      setSearching(false);
    }
  }

  function pickHit(h: Hit) {
    const lat = Number(h.lat);
    const lng = Number(h.lon);
    setPin({ lat, lng });
    place(lat, lng);
    setAddress(h.display_name.split(",").slice(0, 3).join(",").trim());
    setHits([]);
  }

  function locateMe() {
    if (!navigator.geolocation) {
      toast.error("This device can't share its location. Tap the map instead.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords;
        if (!inArea(latitude, longitude)) {
          toast.error("You're outside our Pune pickup area. Search for the pickup spot instead.");
          return;
        }
        setPin({ lat: latitude, lng: longitude });
        place(latitude, longitude);
      },
      () => toast.error("Couldn't get your location. Tap the map instead."),
      { enableHighAccuracy: true, timeout: 10000 }
    );
  }

  const save = useMutation({
    mutationFn: () =>
      apiFetch<Pickup>("/api/learners/me/pickup", {
        method: "PATCH",
        body: JSON.stringify({
          ...(learnerId ? { learner_id: learnerId } : {}),
          ...(tab === "stop"
            ? { mode: "STOP", stop_id: stopId }
            : { mode: "HOME", lat: pin?.lat, lng: pin?.lng, address }),
        }),
      }),
    onSuccess: () => {
      toast.success("Pickup spot saved. The pickup round will use it.");
      qc.invalidateQueries({ queryKey: ["pickup"] });
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const canSave = tab === "stop" ? Boolean(stopId) : Boolean(pin);

  return (
    <div className="space-y-4">
      <div className="inline-flex rounded-full bg-muted p-1 text-sm">
        {(
          [
            ["pin", "Drop a pin"],
            ["stop", "School pickup stop"],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setTab(key)}
            className={`rounded-full px-4 py-1.5 font-medium ${
              tab === key ? "bg-foreground text-background" : "text-muted-foreground"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "pin" ? (
        <div className="space-y-3">
          <div className="flex flex-wrap gap-2">
            <div className="relative min-w-56 flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), search())}
                placeholder="Search an area or landmark, e.g. Baner High Street"
                className="h-10 w-full rounded-full border bg-background pl-9 pr-3 text-sm"
              />
            </div>
            <Button type="button" variant="outline" className="rounded-full" onClick={search} disabled={searching}>
              {searching ? "Searching…" : "Search"}
            </Button>
            <Button type="button" variant="outline" className="rounded-full" onClick={locateMe}>
              <Crosshair className="size-4" /> Use my location
            </Button>
          </div>
          {hits.length > 0 && (
            <ul className="divide-y rounded-2xl border bg-card text-sm">
              {hits.map((h, i) => (
                <li key={i}>
                  <button type="button" className="w-full px-4 py-2.5 text-left hover:bg-muted" onClick={() => pickHit(h)}>
                    {h.display_name}
                  </button>
                </li>
              ))}
            </ul>
          )}
          <div ref={mapEl} className="h-72 w-full overflow-hidden rounded-3xl border bg-muted" />
          <p className="text-xs text-muted-foreground">
            {pin
              ? "Drag the pin or tap the map to move it. It should sit at the gate or the exact spot the car stops."
              : "Tap the map where the car should pick you up, or search above."}
          </p>
          <label className="block space-y-1 text-xs">
            <span className="text-muted-foreground">Landmark or flat/gate details for the instructor (optional)</span>
            <input
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              maxLength={300}
              placeholder="e.g. Gate 2, Sai Heights, opposite the chemist"
              className="h-10 w-full rounded-xl border bg-background px-3 text-sm"
            />
          </label>
        </div>
      ) : (
        <div className="space-y-3">
          {(routes.data ?? []).length === 0 && (
            <p className="text-sm text-muted-foreground">No pickup stops have been set up yet.</p>
          )}
          {(routes.data ?? []).map((r) => (
            <div key={r.id} className="space-y-1.5">
              <p className="text-xs font-semibold text-muted-foreground">{r.name}</p>
              {r.stops.map((s) => (
                <label
                  key={s.id}
                  className="flex cursor-pointer items-center gap-2 rounded-2xl border p-3 text-sm"
                >
                  <input type="radio" name="stop" checked={stopId === s.id} onChange={() => setStopId(s.id)} />
                  <MapPin className="size-4 text-brand-olive" /> {s.name}
                </label>
              ))}
            </div>
          ))}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <Button className="rounded-full" disabled={!canSave || save.isPending} onClick={() => save.mutate()}>
          {save.isPending ? "Saving…" : "Save pickup spot"}
        </Button>
        {current.data && (
          <span className="text-xs text-muted-foreground">
            Now:{" "}
            {current.data.mode === "STOP" && current.data.stop_name
              ? `school stop, ${current.data.stop_name}`
              : current.data.lat !== null
                ? `pin saved${current.data.pickup_address ? `, ${current.data.pickup_address}` : ""}`
                : "nothing saved yet"}
          </span>
        )}
      </div>
    </div>
  );
}
