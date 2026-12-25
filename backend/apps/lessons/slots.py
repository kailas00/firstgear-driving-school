"""Free start times for a day."""

from datetime import date, timedelta

from django.utils import timezone

from apps.fleet.models import Vehicle

from .timetable import DAY_END, DAY_START, Timetable, clock, last_pairing

# Sessions are booked in whole hours: at least 1, at most MAX_HOURS in one go.
MIN_HOURS = 1
MAX_HOURS = 4
DURATION_MINUTES = {
    Vehicle.VehicleType.CAR: 60,
    Vehicle.VehicleType.SCOOTER: 60,
}


def lesson_duration_minutes(vehicle_type: str) -> int:
    return DURATION_MINUTES.get(vehicle_type, 60)


def lesson_hours(start, end) -> int:
    """Course hours a session uses: its length rounded up to whole hours, at least 1."""
    seconds = (end - start).total_seconds()
    return max(MIN_HOURS, int(-(-seconds // 3600)))


def find_slots(
    on_date: date,
    vehicle_type: str,
    learner=None,
    *,
    hours: int = MIN_HOURS,
    now=None,
    moving=None,
) -> list[dict]:
    """Free start times on the hour where an instructor and a car are free for `hours` hours.

    `moving` is a lesson being moved: it doesn't clash with itself, and it keeps its
    instructor and car whenever they are free at the new time.
    """
    from apps.fleet.fuel import estimate_fuel

    now = now or timezone.now()
    duration = timedelta(hours=max(MIN_HOURS, min(MAX_HOURS, hours)))
    day_start, day_end = clock(on_date, DAY_START), clock(on_date, DAY_END)
    if day_end <= now:
        return []

    table = Timetable(day_start, day_end)
    if moving is not None:
        table.release(moving)
    last_instructor, last_vehicle = last_pairing(learner)
    cars = {
        v.id: {
            "id": str(v.id),
            "name": v.name,
            "make_model": v.make_model,
            "registration_number": v.registration_number,
            "fuel_type": v.fuel_type,
            "fuel_cost_per_hour_paise": estimate_fuel(v, 60)["est_cost_paise"],
        }
        for v in table.vehicles
        if v.vehicle_type == vehicle_type
    }

    slots: list[dict] = []
    start = day_start
    while start + duration <= day_end:
        end = start + duration
        if start > now and table.learner_free(learner, start, end):
            people = table.rank_instructors(
                table.free_instructors(vehicle_type, start, end, learner), start, last_instructor
            )
            free = table.free_vehicles(vehicle_type, start, end)
            if people and free:
                if moving is not None:
                    people.sort(key=lambda p: p.user_id != moving.instructor_id)
                chosen = people[0]
                ranked = table.rank_vehicles(free, chosen, last_vehicle)
                if moving is not None:
                    ranked.sort(key=lambda v: v.id != moving.vehicle_id)
                slots.append(
                    {
                        "start": start.isoformat(),
                        "end": end.isoformat(),
                        "instructor_id": str(chosen.user_id),
                        "instructor_name": chosen.user.get_full_name() or chosen.user.username,
                        "usual_instructor": chosen.user_id == last_instructor,
                        "vehicle_id": str(ranked[0].id),
                        "vehicle_name": ranked[0].name,
                        "free_instructors": len(people),
                        "free_vehicles": len(free),
                        "available_vehicles": [cars[v.id] for v in ranked],
                    }
                )
        start += timedelta(hours=1)
    return slots
