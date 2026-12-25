import math
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.utils import timezone

from apps.accounts.models import User
from apps.billing.services import void_extra_hours_bill
from apps.learners.access import notifiable_parents
from apps.lessons.models import Lesson
from apps.lessons.timetable import Timetable, lock_timetable, within_opening_hours
from apps.notifications.senders import notify_users

from .models import RecoveryOption, RecoveryPlan, Unavailability

FAR_FUTURE_DAYS = 365


def _moved_by(minutes: int) -> str:
    """How far a lesson moved, the way a person would say it."""
    days, hours = divmod(minutes, 24 * 60)
    if days and not hours:
        return f"Same hour, {days} day{'s' if days > 1 else ''} away"
    if days:
        return f"{days} day{'s' if days > 1 else ''} away"
    hours, left = divmod(minutes, 60)
    parts = [f"{hours} hour{'s' if hours > 1 else ''}"] if hours else []
    if left:
        parts.append(f"{left} minutes")
    return " ".join(parts) + " away"


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _score_option(
    *,
    same_time: bool,
    same_instructor: bool,
    familiar_vehicle: bool,
    shift_minutes: int,
    extra_km: float = 0.0,
    keeps_day: bool = False,
) -> tuple[int, list[str]]:
    w = getattr(settings, "RECOVERY_WEIGHTS", {})
    score = 0
    reasons: list[str] = []
    if same_time:
        score += w.get("same_time", 40)
        reasons.append("Same original time")
    if same_instructor:
        score += w.get("same_instructor", 25)
        reasons.append("Same instructor")
    if familiar_vehicle:
        score += w.get("familiar_vehicle", 10)
        reasons.append("Familiar vehicle")
    if shift_minutes > 0:
        steps = shift_minutes // 15
        penalty = max(steps * w.get("shift_penalty_per_15m", -1), w.get("shift_penalty_cap", -20))
        score += penalty
        reasons.append(_moved_by(shift_minutes))
    if extra_km > 0:
        penalty = max(
            int(extra_km) * w.get("distance_penalty_per_km", -1),
            w.get("distance_penalty_cap", -10),
        )
        score += penalty
        if extra_km >= 1:
            reasons.append(f"About {round(extra_km)} km extra to pick up")
    if keeps_day:
        score += w.get("keep_day_bonus", 5)
        reasons.append("Same day")
    return score, reasons


def affected_lessons(unavailability: Unavailability) -> list[Lesson]:
    qs = Lesson.objects.select_related(
        "learner__user", "instructor", "vehicle", "enrollment__course"
    ).filter(
        status=Lesson.Status.SCHEDULED,
        start__lt=unavailability.end,
        end__gt=unavailability.start,
    )
    if unavailability.resource_type == Unavailability.ResourceType.VEHICLE:
        qs = qs.filter(vehicle_id=unavailability.vehicle_id)
    else:
        qs = qs.filter(instructor_id=unavailability.instructor_id)
    return list(qs.order_by("start"))


# Where to look for a new time: the same hour, up to 3 hours either side, then the next 3 days.
SHIFTS_MINUTES = (0, 60, -60, 120, -120, 180, -180, 1440, 2880, 4320)
OPTIONS_PER_LESSON = 3
TEST_SOON_DAYS = 14


def _learners_with_test_soon(lessons) -> set:
    from apps.licensing.models import LicenceRecord

    today = timezone.localdate()
    return set(
        LicenceRecord.objects.filter(
            learner_id__in=[x.learner_id for x in lessons if x.learner_id],
            dl_test_date__range=(today, today + timedelta(days=TEST_SOON_DAYS)),
        ).values_list("learner_id", flat=True)
    )


def _known_vehicles(lessons) -> set:
    """(learner, vehicle) pairs with at least two finished lessons together."""
    return set(
        Lesson.objects.filter(
            learner_id__in=[x.learner_id for x in lessons if x.learner_id], status=Lesson.Status.COMPLETED
        )
        .values("learner_id", "vehicle_id")
        .annotate(n=Count("id"))
        .filter(n__gte=2)
        .values_list("learner_id", "vehicle_id")
    )


def _best_options(table: Timetable, lesson: Lesson, known: set) -> list[dict]:
    """The best instructor and car for each possible time, then the best few times."""
    vtype = lesson.vehicle.vehicle_type
    now = timezone.now()
    found = []
    for shift in SHIFTS_MINUTES:
        start = lesson.start + timedelta(minutes=shift)
        end = lesson.end + timedelta(minutes=shift)
        if start <= now or not within_opening_hours(start, end):
            continue
        if not table.learner_free(lesson.learner, start, end):
            continue
        candidates = []
        for prof in table.rank_instructors(table.free_instructors(vtype, start, end, lesson.learner), start):
            for veh in table.free_vehicles(vtype, start, end):
                score, reasons = _score_option(
                    same_time=shift == 0,
                    same_instructor=prof.user_id == lesson.instructor_id,
                    familiar_vehicle=(lesson.learner_id, veh.id) in known,
                    shift_minutes=abs(shift),
                )
                candidates.append(
                    {
                        "new_start": start,
                        "new_end": end,
                        "new_vehicle": veh,
                        "new_instructor": prof.user,
                        "score": score,
                        "reasons": reasons,
                    }
                )
        if candidates:
            found.append(max(candidates, key=lambda c: c["score"]))
    found.sort(key=lambda c: c["score"], reverse=True)
    return found[:OPTIONS_PER_LESSON]


def generate_recovery_plan(unavailability: Unavailability) -> RecoveryPlan | None:
    """Suggest up to three new times for every lesson hit by this problem.

    Order matters, because an early lesson can take the last free car. Learners with a
    test in the next two weeks go first, then whoever has the fewest suitable
    instructors, then the earliest lesson.
    """
    lessons = affected_lessons(unavailability)
    if not lessons:
        return None
    margin = timedelta(minutes=max(SHIFTS_MINUTES))
    table = Timetable(min(x.start for x in lessons), max(x.end for x in lessons) + margin)
    urgent, known = _learners_with_test_soon(lessons), _known_vehicles(lessons)
    lessons.sort(
        key=lambda x: (
            x.learner_id not in urgent,
            len(table.suitable_instructors(x.vehicle.vehicle_type, x.learner)),
            x.start,
        )
    )
    # These lessons are all moving, so none of them blocks another's new time.
    for lesson in lessons:
        table.release(lesson)

    with transaction.atomic():
        plan = RecoveryPlan.objects.create(trigger=unavailability, status=RecoveryPlan.Status.DRAFT)
        rows = []
        for lesson in lessons:
            top = _best_options(table, lesson, known)
            rows += [
                RecoveryOption(plan=plan, lesson=lesson, rank=rank, **option)
                for rank, option in enumerate(top, start=1)
            ]
            if top:
                best = top[0]
                table.hold(
                    lesson.id, best["new_start"], best["new_end"],
                    best["new_instructor"].id, best["new_vehicle"].id, lesson.learner_id,
                )
        RecoveryOption.objects.bulk_create(rows)
        return plan


def option_still_free(option: RecoveryOption, lesson: Lesson) -> bool:
    """Has anything changed since the plan was made?"""
    table = Timetable(option.new_start, option.new_end)
    table.release(lesson)
    vtype = lesson.vehicle.vehicle_type
    start, end = option.new_start, option.new_end
    return (
        start > timezone.now()
        and table.learner_free(lesson.learner, start, end)
        and any(p.user_id == option.new_instructor_id for p in table.free_instructors(vtype, start, end, lesson.learner))
        and any(v.id == option.new_vehicle_id for v in table.free_vehicles(vtype, start, end))
    )


def create_unavailability(
    *,
    resource_type: str,
    start,
    end,
    reason: str,
    vehicle=None,
    instructor=None,
    source_ref: str = "",
    created_by=None,
    active: bool = True,
) -> tuple[Unavailability, RecoveryPlan | None]:
    unavail = Unavailability.objects.create(
        resource_type=resource_type,
        vehicle=vehicle,
        instructor=instructor,
        start=start,
        end=end,
        reason=reason,
        source_ref=source_ref,
        active=active,
        created_by=created_by,
    )
    plan = generate_recovery_plan(unavail) if active else None
    return unavail, plan


class _Stale(Exception):
    """Rolls back a half-applied plan."""


def approve_plan(plan: RecoveryPlan, choices: dict[str, str], actor) -> tuple[bool, list[str]]:
    """Apply every choice, or none of them. Returns (ok, lessons whose option has gone)."""
    from apps.lessons.credits import restore_for_school_cancel

    if plan.status != RecoveryPlan.Status.DRAFT:
        raise ValueError("Only DRAFT plans can be approved.")
    allowed = {str(x) for x in plan.options.values_list("lesson_id", flat=True)}
    allowed |= {str(x.id) for x in affected_lessons(plan.trigger)}
    if set(map(str, choices)) - allowed:
        raise ValueError("Some of these lessons are not part of this plan.")

    stale: list[str] = []
    notices: list[tuple[list, str]] = []
    try:
        with transaction.atomic():
            lock_timetable()
            for lesson_id, choice in choices.items():
                lesson = (
                    Lesson.objects.select_for_update(of=("self",))
                    .select_related("learner__user", "instructor", "vehicle")
                    .get(pk=lesson_id)
                )
                if lesson.status != Lesson.Status.SCHEDULED:
                    stale.append(str(lesson_id))
                    continue
                if choice == "cancel":
                    broke = plan.trigger.reason == Unavailability.Reason.BREAKDOWN
                    lesson.status = (
                        Lesson.Status.BREAKDOWN_AFFECTED if broke else Lesson.Status.SCHOOL_CANCELLED
                    )
                    lesson.save(update_fields=["status", "updated_at"])
                    restore_for_school_cancel(lesson, "Recovery plan cancellation", actor=actor)
                    void_extra_hours_bill(lesson, actor=actor)
                    msg = (
                        "FirstGear: Your upcoming lesson was cancelled due to a school schedule change. "
                        "Your credit has been restored."
                    )
                else:
                    opt = plan.options.select_related("new_vehicle", "new_instructor").filter(
                        pk=choice, lesson_id=lesson_id
                    ).first()
                    if opt is None or not option_still_free(opt, lesson) or not _move_to(lesson, opt):
                        stale.append(str(lesson_id))
                        continue
                    when = timezone.localtime(opt.new_start).strftime("%d %b, %I:%M %p")
                    msg = f"FirstGear: Your lesson has been rescheduled to {when}."
                people = []
                if lesson.learner is not None:
                    people = [lesson.learner.user, *notifiable_parents(lesson.learner)]
                notices.append(([*people, lesson.instructor], msg))
            if stale:
                raise _Stale

            plan.status = RecoveryPlan.Status.APPROVED
            plan.approved_by = actor
            plan.approved_at = timezone.now()
            plan.choices_json = choices
            plan.save(update_fields=["status", "approved_by", "approved_at", "choices_json", "updated_at"])
            transaction.on_commit(
                lambda: [notify_users(ps, m, subject="Change to your lesson") for ps, m in notices]
            )
    except _Stale:
        plan.options.filter(pk__in=[c for lid, c in choices.items() if str(lid) in stale and c != "cancel"]).update(
            stale=True
        )
        return False, stale
    return True, []


def _move_to(lesson: Lesson, opt: RecoveryOption) -> bool:
    lesson.start, lesson.end = opt.new_start, opt.new_end
    lesson.vehicle, lesson.instructor = opt.new_vehicle, opt.new_instructor
    try:
        with transaction.atomic():
            lesson.save(update_fields=["start", "end", "vehicle", "instructor", "updated_at"])
            opt.chosen = True
            opt.save(update_fields=["chosen", "updated_at"])
    except IntegrityError:
        return False
    return True
