"""A pretend instructor car that does today's pickup round in Pune, for demos.

The stops are the Pune areas learners are picked up in. Privacy: we only ever use
a fixed centre point for each known area, never a learner's own coordinates, so
nothing personal is shown to other users or sent to the routing service. The order and the road path come
from OSRM's trip service (shortest round trip that starts and ends at the school),
fetched once and cached. If OSRM can't be reached we fall back to a nearest-first
order with straight lines, and say so.

The car's position depends only on the clock, so every viewer sees the same car
in the same place and nothing has to keep running in the background.
"""

import math
import time

import requests
from django.conf import settings
from django.core.cache import cache
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.learners.models import Learner

from .services import haversine_km

OSRM_TRIP = "https://router.project-osrm.org/trip/v1/driving"
SCHOOL = ("FirstGear school, Kothrud", 18.5074, 73.8077)
MAX_PICKUPS = 6
SPEED_KMH = 25  # typical Pune city driving speed; the round runs in real time


def loop_seconds(total_km: float) -> float:
    """How long one full round takes at city speed."""
    return max(60.0, total_km / SPEED_KMH * 3600)
PLAN_CACHE_SECONDS = 6 * 3600

# Public centre points of Pune areas (not anyone's address).
AREA_CENTRES = {
    "baner": ("Baner", 18.5590, 73.7868),
    "aundh": ("Aundh", 18.5589, 73.8079),
    "kothrud": ("Kothrud", 18.5038, 73.8075),
    "viman nagar": ("Viman Nagar", 18.5679, 73.9143),
    "wakad": ("Wakad", 18.5991, 73.7629),
    "deccan": ("Deccan Gymkhana", 18.5167, 73.8415),
    "kalyani nagar": ("Kalyani Nagar", 18.5486, 73.9023),
    "magarpatta": ("Magarpatta", 18.5158, 73.9272),
    "koregaon park": ("Koregaon Park", 18.5362, 73.8939),
    "shivajinagar": ("Shivajinagar", 18.5308, 73.8475),
    "balewadi": ("Balewadi", 18.5725, 73.7732),
    "hadapsar": ("Hadapsar", 18.5089, 73.9260),
}


def _area_of(address: str):
    text = (address or "").lower()
    for key, centre in AREA_CENTRES.items():
        if key in text:
            return centre
    return None


def _pickup_stops() -> list[tuple[str, float, float]]:
    """Pune areas that learners are picked up in, as area centre points only."""
    seen: set[str] = set()
    stops = []
    for address in Learner.objects.exclude(pickup_address="").order_by("user__username").values_list(
        "pickup_address", flat=True
    ):
        centre = _area_of(address)
        if centre is None or centre[0] in seen:
            continue
        seen.add(centre[0])
        name, lat, lng = centre
        stops.append((f"Pickup · {name}", lat, lng))
        if len(stops) >= MAX_PICKUPS:
            break
    return stops


def _nearest_first(stops):
    """Fallback order: always drive to the closest stop not yet visited."""
    order = [stops[0]]
    left = stops[1:]
    while left:
        here = order[-1]
        nxt = min(left, key=lambda s: haversine_km(here[1], here[2], s[1], s[2]))
        order.append(nxt)
        left.remove(nxt)
    return order


def plan_round(stops: list[tuple[str, float, float]]) -> dict:
    """Best order to visit `stops` (the first one is the start) and the road path for it."""
    key = "demo_trip:" + "|".join(f"{lat:.4f},{lng:.4f}" for _, lat, lng in stops)
    cached = cache.get(key)
    if cached is not None:
        return cached
    if len(stops) >= 2:
        coords = ";".join(f"{lng},{lat}" for _, lat, lng in stops)
        try:
            resp = requests.get(
                f"{OSRM_TRIP}/{coords}",
                params={"source": "first", "roundtrip": "true", "overview": "full", "geometries": "geojson"},
                timeout=8,
            )
            data = resp.json()
            if resp.status_code == 200 and data.get("code") == "Ok":
                order = sorted(range(len(stops)), key=lambda i: data["waypoints"][i]["waypoint_index"])
                plan = {
                    "stops": [stops[i] for i in order],
                    "path": [(pt[1], pt[0]) for pt in data["trips"][0]["geometry"]["coordinates"]],
                    "road": True,
                }
                cache.set(key, plan, PLAN_CACHE_SECONDS)
                return plan
        except (requests.RequestException, ValueError, KeyError, IndexError):
            pass
    ordered = _nearest_first(list(stops))
    plan = {"stops": ordered, "path": [(lat, lng) for _, lat, lng in ordered + [ordered[0]]], "road": False}
    cache.set(key, plan, 300)  # try the road route again in a few minutes
    return plan


def _bearing(lat1, lng1, lat2, lng2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lng2 - lng1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def _stop_marks(path, cum, stops) -> list[float]:
    """Distance along the path at which the car reaches each stop, in visiting order."""
    marks, start = [0.0], 0
    for _, lat, lng in stops[1:]:
        best = min(range(start, len(path)), key=lambda j: haversine_km(lat, lng, *path[j]))
        marks.append(cum[best])
        start = best
    return marks


def demo_position(now: float | None = None, *, include_path: bool = False) -> dict:
    plan = plan_round([SCHOOL, *_pickup_stops()])
    path, ordered = list(plan["path"]), plan["stops"]
    if len(path) < 2:
        path = [(SCHOOL[1], SCHOOL[2]), (SCHOOL[1] + 0.002, SCHOOL[2]), (SCHOOL[1], SCHOOL[2])]
    cum = [0.0]
    for a, b in zip(path, path[1:]):
        cum.append(cum[-1] + haversine_km(*a, *b))
    total = cum[-1] or 1e-9
    marks = _stop_marks(path, cum, ordered)

    now = time.time() if now is None else now
    loop = loop_seconds(total)
    target = ((now % loop) / loop) * total

    seg = next((i for i in range(len(cum) - 1) if cum[i + 1] >= target), len(cum) - 2)
    a, b = path[seg], path[seg + 1]
    seg_len = cum[seg + 1] - cum[seg]
    f = 0.0 if seg_len == 0 else (target - cum[seg]) / seg_len
    lat = a[0] + (b[0] - a[0]) * f
    lng = a[1] + (b[1] - a[1]) * f

    upcoming = [i for i, m in enumerate(marks) if m > target]
    if upcoming:
        next_i, next_at = upcoming[0], marks[upcoming[0]]
    else:  # last leg: heading back to the school
        next_i, next_at = 0, total
    next_name = ordered[next_i][0]

    payload = {
        "simulated": True,
        "road_route": plan["road"],
        "route_name": "Today's pickup round",
        "lat": round(lat, 6),
        "lng": round(lng, 6),
        "heading": round(_bearing(*a, *b), 1),
        "next_stop": next_name,
        "next_stop_index": next_i,
        "destination": next_name,
        "eta_minutes": max(0, math.ceil((next_at - target) / SPEED_KMH * 60)),
        "round_km": round(total, 1),
        "speed_kmh": SPEED_KMH,
        "stops": [{"name": n, "lat": la, "lng": ln, "order": i} for i, (n, la, ln) in enumerate(ordered)],
        "instructor": "Sneha Joshi",
        "vehicle": "Swift (dual brake) · MH12 DEMO",
        "updated_at": now,
    }
    if include_path:
        payload["path"] = [[round(p[0], 6), round(p[1], 6)] for p in path]
    return payload


class DemoLiveView(APIView):
    """GET /api/tracking/demo/live: where the demo car is right now (demo mode only).

    Add ?full=1 once to also get the road path to draw.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not getattr(settings, "DEMO_MODE", False):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(demo_position(include_path=request.query_params.get("full") == "1"))
