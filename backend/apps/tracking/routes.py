import math

import requests
from django.conf import settings
from django.core.cache import cache

OSRM_BASE = "https://router.project-osrm.org/route/v1/driving"


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def resolve_pickup_coords(learner) -> tuple[float | None, float | None]:
    """Return effective pickup coordinates (stop coords when mode is STOP)."""
    if learner is None:
        return None, None
    if learner.pickup_mode == "STOP" and learner.pickup_stop_id and learner.pickup_stop:
        return float(learner.pickup_stop.lat), float(learner.pickup_stop.lng)
    if learner.pickup_lat is not None and learner.pickup_lng is not None:
        return float(learner.pickup_lat), float(learner.pickup_lng)
    return None, None


def compute_route_path(stops: list[tuple[float, float]]) -> list[list[float]]:
    """Ask public OSRM for road geometry (5s timeout); fall back to straight lines."""
    if len(stops) < 2:
        return [[lat, lng] for lat, lng in stops]
    coords = ";".join(f"{lng},{lat}" for lat, lng in stops)
    url = f"{OSRM_BASE}/{coords}?overview=full&geometries=geojson"
    try:
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            geom = data["routes"][0]["geometry"]["coordinates"]
            return [[pt[1], pt[0]] for pt in geom]
    except Exception:
        pass
    return [[lat, lng] for lat, lng in stops]


def estimate_eta_with_method(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float,
) -> tuple[int, str]:
    """Return (eta_minutes, method) using cached OSRM (3s timeout) or straight-line fallback."""
    cache_key = f"eta_osrm:{round(lat1, 3)}:{round(lng1, 3)}:{round(lat2, 3)}:{round(lng2, 3)}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    url = f"{OSRM_BASE}/{lng1},{lat1};{lng2},{lat2}?overview=false"
    try:
        resp = requests.get(url, timeout=3)
        if resp.status_code == 200:
            seconds = float(resp.json()["routes"][0]["duration"])
            result = (max(1, round(seconds / 60.0)), "osrm")
            cache.set(cache_key, result, timeout=30)
            return result
    except Exception:
        pass

    speed = float(getattr(settings, "AVERAGE_SPEED_KMPH", 25) or 25)
    km = haversine_km(lat1, lng1, lat2, lng2)
    minutes = max(1, round((km / max(speed, 1.0)) * 60.0))
    return minutes, "haversine"
