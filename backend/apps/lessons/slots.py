from datetime import date, datetime, time, timedelta

from django.utils import timezone

from apps.accounts.models import InstructorProfile, User
from apps.fleet.models import Breakdown, Vehicle

from .models import Lesson

DAY_START = time(6, 0)
DAY_END = time(20, 0)
MIDDAY = time(13, 0)
GRID_MINUTES = 15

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


def _shift_bounds(shift: str, on_date: date, tz):
    if shift == InstructorProfile.Shift.MORNING:
        return (
            timezone.make_aware(datetime.combine(on_date, DAY_START), tz),
            timezone.make_aware(datetime.combine(on_date, MIDDAY), tz),
        )
    if shift == InstructorProfile.Shift.EVENING:
        return (
            timezone.make_aware(datetime.combine(on_date, MIDDAY), tz),
            timezone.make_aware(datetime.combine(on_date, DAY_END), tz),
        )
    return (
        timezone.make_aware(datetime.combine(on_date, DAY_START), tz),
        timezone.make_aware(datetime.combine(on_date, DAY_END), tz),
    )


def _overlaps(start_a, end_a, start_b, end_b) -> bool:
    return start_a < end_b and end_a > start_b


def eligible_instructors(vehicle_type: str, learner=None):
    qs = InstructorProfile.objects.select_related("user").filter(
        is_active=True,
        user__is_active=True,
    )
    if vehicle_type == Vehicle.VehicleType.CAR:
        qs = qs.filter(teaches_car=True)
    elif vehicle_type == Vehicle.VehicleType.SCOOTER:
        qs = qs.filter(teaches_scooter=True)
    if learner is not None and learner.prefers_female_instructor:
        qs = qs.filter(user__gender=User.Gender.FEMALE)
    return list(qs.order_by("user__username"))


def available_vehicles(vehicle_type: str):
    broken_vehicle_ids = set(
        Breakdown.objects.filter(
            status__in=[Breakdown.Status.OPEN, Breakdown.Status.IN_PROGRESS]
        ).values_list("vehicle_id", flat=True)
    )
    try:
        from apps.recovery.models import Unavailability

        now = timezone.now()
        broken_vehicle_ids.update(
            Unavailability.objects.filter(
                resource_type=Unavailability.ResourceType.VEHICLE,
                active=True,
                start__lte=now,
                end__gt=now,
            ).values_list("vehicle_id", flat=True)
        )
    except Exception:
        pass
    return list(
        Vehicle.objects.filter(
            vehicle_type=vehicle_type,
            status=Vehicle.Status.AVAILABLE,
        )
        .exclude(id__in=broken_vehicle_ids)
        .order_by("name")
    )


def _day_hours(rows, instructor_id) -> float:
    return sum(
        (r["end"] - r["start"]).total_seconds() / 3600 for r in rows if r["instructor_id"] == instructor_id
    )


def find_slots(
    on_date: date,
    vehicle_type: str,
    learner=None,
    *,
    hours: int = MIN_HOURS,
    now=None,
) -> list[dict]:
    """Free start times on the hour where an instructor and a car are free for `hours` hours."""
    if now is None:
        now = timezone.now()
    tz = timezone.get_current_timezone()
    duration = timedelta(hours=max(MIN_HOURS, min(MAX_HOURS, hours)))

    instructors = eligible_instructors(vehicle_type, learner=learner)
    vehicles = available_vehicles(vehicle_type)
    if not instructors or not vehicles:
        return []

    day_start = timezone.make_aware(datetime.combine(on_date, DAY_START), tz)
    day_end = timezone.make_aware(datetime.combine(on_date, DAY_END), tz)

    scheduled = list(
        Lesson.objects.filter(
            status=Lesson.Status.SCHEDULED,
            start__lt=day_end,
            end__gt=day_start,
        ).values("instructor_id", "vehicle_id", "learner_id", "start", "end")
    )

    inst_busy: dict = {}
    veh_busy: dict = {}
    learner_busy: list[tuple] = []
    for row in scheduled:
        inst_busy.setdefault(row["instructor_id"], []).append((row["start"], row["end"]))
        veh_busy.setdefault(row["vehicle_id"], []).append((row["start"], row["end"]))
        if learner is not None and row["learner_id"] == learner.id:
            learner_busy.append((row["start"], row["end"]))

    # Also treat active Unavailability records as busy for both vehicles & instructors.
    try:
        from apps.recovery.models import Unavailability

        for u in Unavailability.objects.filter(
            active=True, start__lt=day_end, end__gt=day_start
        ).values("resource_type", "instructor_id", "vehicle_id", "start", "end"):
            if u["resource_type"] == Unavailability.ResourceType.INSTRUCTOR and u["instructor_id"]:
                inst_busy.setdefault(u["instructor_id"], []).append((u["start"], u["end"]))
            elif u["resource_type"] == Unavailability.ResourceType.VEHICLE and u["vehicle_id"]:
                veh_busy.setdefault(u["vehicle_id"], []).append((u["start"], u["end"]))
    except Exception:
        pass

    inst_shifts = {
        p.user_id: _shift_bounds(p.shift, on_date, tz)
        for p in instructors
    }

    slots: list[dict] = []
    cursor = day_start
    step = timedelta(hours=1)
    while cursor + duration <= day_end:
        slot_end = cursor + duration
        if cursor > now and not any(_overlaps(cursor, slot_end, b0, b1) for b0, b1 in learner_busy):
            free_insts = []
            for prof in instructors:
                s_start, s_end = inst_shifts[prof.user_id]
                if cursor < s_start or slot_end > s_end:
                    continue
                if any(_overlaps(cursor, slot_end, b0, b1) for b0, b1 in inst_busy.get(prof.user_id, ())):
                    continue
                free_insts.append(prof.user)

            free_vehs = []
            if free_insts:
                for veh in vehicles:
                    if any(_overlaps(cursor, slot_end, b0, b1) for b0, b1 in veh_busy.get(veh.id, ())):
                        continue
                    free_vehs.append(veh)

            if free_insts and free_vehs:
                # Fair share: offer the instructor with the fewest hours booked that day.
                chosen_inst = min(free_insts, key=lambda u: _day_hours(scheduled, u.id))
                chosen_veh = free_vehs[0]
                from apps.fleet.fuel import estimate_fuel

                slots.append(
                    {
                        "start": cursor.isoformat(),
                        "end": slot_end.isoformat(),
                        "instructor_id": str(chosen_inst.id),
                        "instructor_name": chosen_inst.get_full_name() or chosen_inst.username,
                        "vehicle_id": str(chosen_veh.id),
                        "vehicle_name": chosen_veh.name,
                        "free_instructors": len(free_insts),
                        "free_vehicles": len(free_vehs),
                        "available_vehicles": [
                            {
                                "id": str(v.id),
                                "name": v.name,
                                "make_model": v.make_model,
                                "registration_number": v.registration_number,
                                "fuel_type": v.fuel_type,
                                "fuel_cost_per_hour_paise": estimate_fuel(v, 60)["est_cost_paise"],
                            }
                            for v in free_vehs
                        ],
                    }
                )
        cursor += step

    return slots
