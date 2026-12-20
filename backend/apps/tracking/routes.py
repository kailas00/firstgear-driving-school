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


# Public routing servers only offer the car profile; that is fine for scooters on Pune city roads.
ROAD_SERVERS = (
    "https://router.project-osrm.org/route/v1/driving",
    "https://routing.openstreetmap.de/routed-car/route/v1/driving",
)
ROAD_TIMEOUT_S = 6
ROAD_BUDGET_S = 20
ROAD_CACHE_TTL = 6 * 60 * 60


def _fetch_road_leg(points: list[tuple[float, float]], deadline: float):
    """Try each server (public OSRM gets one retry). Return (path, distance_m, duration_s) or None."""
    import time

    coords = ";".join(f"{lng:.5f},{lat:.5f}" for lat, lng in points)
    query = "?overview=full&geometries=geojson"
    for idx, base in enumerate(ROAD_SERVERS):
        for _attempt in range(2 if idx == 0 else 1):
            remaining = deadline - time.monotonic()
            if remaining <= 0.5:
                return None
            try:
                resp = requests.get(f"{base}/{coords}{query}", timeout=min(ROAD_TIMEOUT_S, remaining))
                if resp.status_code == 200:
                    route = resp.json()["routes"][0]
                    geom = route["geometry"]["coordinates"]
                    if len(geom) >= 2:
                        return (
                            [[pt[1], pt[0]] for pt in geom],
                            int(round(float(route["distance"]))),
                            int(round(float(route["duration"]))),
                        )
            except Exception:
                pass
    return None


def road_route(points: list[tuple[float, float]]) -> dict:
    """Road geometry through `points`; legs that cannot be routed fall back to straight lines."""
    import time

    key = "road_route:" + ";".join(f"{round(lat, 5)},{round(lng, 5)}" for lat, lng in points)
    cached = cache.get(key)
    if cached is not None:
        return cached

    deadline = time.monotonic() + ROAD_BUDGET_S
    whole = _fetch_road_leg(points, deadline)
    if whole is not None:
        result = {"path": whole[0], "distance_m": whole[1], "duration_s": whole[2], "source": "road"}
        cache.set(key, result, timeout=ROAD_CACHE_TTL)
        return result

    path: list[list[float]] = []
    dist = dur = 0
    straight = 0
    for a, b in zip(points, points[1:]):
        leg = _fetch_road_leg([a, b], deadline)
        if leg is None:
            straight += 1
            seg = [[a[0], a[1]], [b[0], b[1]]]
            km = haversine_km(a[0], a[1], b[0], b[1])
            dist += int(km * 1000)
        else:
            seg = leg[0]
            dist += leg[1]
            dur += leg[2]
        path.extend(seg if not path else seg[1:])
    result = {
        "path": path,
        "distance_m": dist or None,
        "duration_s": dur or None,
        "source": "straight" if straight else "road",
        "straight_legs": straight,
    }
    if not straight:
        cache.set(key, result, timeout=ROAD_CACHE_TTL)
    return result
