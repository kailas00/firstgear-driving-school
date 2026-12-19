"""A pretend instructor car that drives a Pune pickup route, for demos.

The position depends only on the clock, so every viewer sees the same car in
the same place, and nothing has to keep running in the background.
"""

import math
import time

from django.conf import settings
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import PickupRoute
from .services import haversine_km

FALLBACK_ROUTE = {
    "name": "Kothrud – Deccan Loop (Demo)",
    "stops": [
        ("Kothrud Depot", 18.5074, 73.8077),
        ("Karve Statue", 18.5018, 73.8219),
        ("Nal Stop", 18.5071, 73.8312),
        ("Deccan Gymkhana", 18.5167, 73.8412),
    ],
}
LOOP_SECONDS = 180  # one way; the car then drives back
SPEED_KMH = 25


def _route():
    route = PickupRoute.objects.filter(active=True).prefetch_related("stops").order_by("shift", "name").first()
    if route is not None:
        stops = [(s.name, float(s.lat), float(s.lng)) for s in route.stops.all()]
        if len(stops) >= 2:
            return route.name, stops
    return FALLBACK_ROUTE["name"], FALLBACK_ROUTE["stops"]


def _bearing(lat1, lng1, lat2, lng2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lng2 - lng1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def demo_position(now: float | None = None) -> dict:
    name, stops = _route()
    points = [(lat, lng) for _, lat, lng in stops]
    legs = [haversine_km(*points[i], *points[i + 1]) for i in range(len(points) - 1)]
    total = sum(legs) or 1e-9

    now = time.time() if now is None else now
    phase = (now % (2 * LOOP_SECONDS)) / LOOP_SECONDS  # 0..2
    outbound = phase <= 1
    frac = phase if outbound else 2 - phase
    target = frac * total

    travelled = 0.0
    for i, leg in enumerate(legs):
        if travelled + leg >= target or i == len(legs) - 1:
            f = 0 if leg == 0 else min(1.0, (target - travelled) / leg)
            a, b = points[i], points[i + 1]
            lat = a[0] + (b[0] - a[0]) * f
            lng = a[1] + (b[1] - a[1]) * f
            heading = _bearing(*a, *b) if outbound else _bearing(*b, *a)
            next_index = i + 1 if outbound else i
            break
        travelled += leg

    remaining_km = (total - target) if outbound else target
    destination = stops[-1][0] if outbound else stops[0][0]
    return {
        "simulated": True,
        "route_name": name,
        "lat": round(lat, 6),
        "lng": round(lng, 6),
        "heading": round(heading, 1),
        "next_stop": stops[next_index][0],
        "destination": destination,
        "eta_minutes": max(0, math.ceil(remaining_km / SPEED_KMH * 60)),
        "speed_kmh": SPEED_KMH,
        "stops": [{"name": n, "lat": la, "lng": ln} for n, la, ln in stops],
        "instructor": "Sneha Joshi",
        "vehicle": "Swift (dual brake) · MH12 DEMO",
        "updated_at": now,
    }


class DemoLiveView(APIView):
    """GET /api/tracking/demo/live: where the demo car is right now (demo mode only)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not getattr(settings, "DEMO_MODE", False):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(demo_position())
