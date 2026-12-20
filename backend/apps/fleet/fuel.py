"""Fuel cost ESTIMATE for the school's cars and scooters.

Nothing here is measured. It is a guess built from lesson hours, a typical
city mileage for the car model, and a fuel price. All numbers are editable:
- mileage: set ``Vehicle.mileage_kmpl`` on the car (wins over the table below)
- price: set FUEL_PRICE_PER_LITRE_PAISE in settings / env (editable defaults)
- speed: change AVG_LESSON_KMH
"""
from datetime import date, datetime, time
from decimal import Decimal

from django.conf import settings
from django.utils import timezone

# Lessons are slow: stops, idling, lots of clutch work.
AVG_LESSON_KMH = 18

# Typical REAL city mileage (km per litre, km per kg for CNG) of cars used by Indian
# driving schools: about 70-80% of the rated figure. Estimates only.
# Keys are lowercase with spaces/dashes removed. First match wins, so put
# the more specific names first.
TYPICAL_MILEAGE_KMPL = [
    ("dzire", 17),
    ("alto", 18),
    ("wagonr", 17),
    ("celerio", 19),
    ("grandi10", 16),
    ("i10", 16),
    ("i20", 16),
    ("swift", 16),
    ("etiosliva", 15),
    ("etios", 15),
    ("glanza", 15),
    ("tiago", 16),
    ("amaze", 16),
    ("ertiga", 14),
]
SCOOTER_KEYWORDS = ["activa", "dio", "jupiter", "access"]
FALLBACK_CAR_KMPL = 15
FALLBACK_SCOOTER_KMPL = 45

# Used if the setting is missing (e.g. in tests with override_settings).
DEFAULT_PRICE_PER_LITRE_PAISE = {"PETROL": 10500, "DIESEL": 9200, "CNG": 9000}


def _norm(text: str) -> str:
    return "".join(ch for ch in (text or "").lower() if ch.isalnum())


def typical_mileage_kmpl(make_model: str, vehicle_type: str = "CAR") -> float:
    """Guess km per litre from the make/model text (case-insensitive substring match)."""
    key = _norm(make_model)
    for word in SCOOTER_KEYWORDS:
        if word in key:
            return FALLBACK_SCOOTER_KMPL
    for word, kmpl in TYPICAL_MILEAGE_KMPL:
        if word in key:
            return kmpl
    return FALLBACK_SCOOTER_KMPL if vehicle_type == "SCOOTER" else FALLBACK_CAR_KMPL


def mileage_for(vehicle) -> float:
    if vehicle.mileage_kmpl:
        return float(vehicle.mileage_kmpl)
    return float(typical_mileage_kmpl(vehicle.make_model, vehicle.vehicle_type))


def fuel_price_paise(fuel_type: str) -> int:
    prices = getattr(settings, "FUEL_PRICE_PER_LITRE_PAISE", None) or DEFAULT_PRICE_PER_LITRE_PAISE
    return int(prices.get(fuel_type, DEFAULT_PRICE_PER_LITRE_PAISE["PETROL"]))


def estimate_fuel(vehicle, lesson_minutes_total: float) -> dict:
    """Pure maths: minutes driven -> km, litres, cost (paise)."""
    hours = max(float(lesson_minutes_total or 0), 0.0) / 60.0
    km = hours * AVG_LESSON_KMH
    kmpl = mileage_for(vehicle)
    litres = km / kmpl if kmpl > 0 else 0.0
    cost = round(litres * fuel_price_paise(vehicle.fuel_type))
    return {
        "mileage_kmpl_used": kmpl,
        "hours": round(hours, 2),
        "est_km": round(km, 1),
        "est_litres": round(litres, 2),
        "est_cost_paise": int(cost),
    }


def fuel_estimate_by_vehicle(start: date, end: date) -> dict:
    """Estimate fuel per vehicle for COMPLETED/ATTENDED lessons that start in [start, end]."""
    from apps.lessons.models import Lesson

    from .models import Vehicle

    tz = timezone.get_current_timezone()
    start_dt = timezone.make_aware(datetime.combine(start, time.min), tz)
    end_dt = timezone.make_aware(datetime.combine(end, time.max), tz)
    minutes: dict = {}
    rows = Lesson.objects.filter(
        status__in=[Lesson.Status.COMPLETED, Lesson.Status.ATTENDED],
        start__gte=start_dt,
        start__lte=end_dt,
    ).values("vehicle_id", "start", "end")
    for r in rows:
        minutes[r["vehicle_id"]] = minutes.get(r["vehicle_id"], 0.0) + (
            (r["end"] - r["start"]).total_seconds() / 60.0
        )

    from django.db.models import Count, Sum

    from .models import FuelLog

    actual = {
        r["vehicle_id"]: r
        for r in FuelLog.objects.filter(filled_on__gte=start, filled_on__lte=end)
        .values("vehicle_id")
        .annotate(paise=Sum("cost_paise"), n=Count("id"))
    }

    vehicles = []
    for v in Vehicle.objects.order_by("name"):
        est = estimate_fuel(v, minutes.get(v.id, 0.0))
        a = actual.get(v.id)
        est["actual_paise"] = int(a["paise"]) if a else 0
        est["actual_entries"] = a["n"] if a else 0
        est["source"] = "recorded" if a else "estimate"
        vehicles.append(
            {
                "vehicle_id": str(v.id),
                "name": v.name,
                "registration": v.registration_number,
                "make_model": v.make_model,
                "fuel_type": v.fuel_type,
                **est,
            }
        )
    totals = {
        "hours": round(sum(x["hours"] for x in vehicles), 2),
        "est_km": round(sum(x["est_km"] for x in vehicles), 1),
        "est_litres": round(sum(x["est_litres"] for x in vehicles), 2),
        "est_cost_paise": sum(x["est_cost_paise"] for x in vehicles),
        "actual_paise": sum(x["actual_paise"] for x in vehicles),
        "actual_entries": sum(x["actual_entries"] for x in vehicles),
    }
    recorded = sum(1 for x in vehicles if x["source"] == "recorded")
    if recorded == 0:
        totals["total_source"] = "estimate"
    elif recorded == len(vehicles):
        totals["total_source"] = "recorded"
    else:
        totals["total_source"] = "mixed"
    totals["recorded_vehicles"] = recorded
    totals["vehicle_count"] = len(vehicles)
    return {"from": start.isoformat(), "to": end.isoformat(), "vehicles": vehicles,
        "totals": totals, "total_source": totals["total_source"]}
