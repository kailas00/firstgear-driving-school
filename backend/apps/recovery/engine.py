import math
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import User
from apps.learners.access import notifiable_parents
from apps.lessons.models import Lesson
from apps.lessons.slots import available_vehicles, eligible_instructors
from apps.notifications.senders import notify_users

from .models import RecoveryOption, RecoveryPlan, Unavailability

FAR_FUTURE_DAYS = 365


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
        reasons.append(f"Shifted by {shift_minutes} min")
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


def _has_conflict(
    start, end, vehicle_id, instructor_id, learner_id, tentative: list[tuple], exclude_lesson_id=None
) -> bool:
    for t_start, t_end, t_veh, t_inst, t_lrn in tentative:
        if start < t_end and end > t_start:
            if t_veh == vehicle_id or t_inst == instructor_id or (learner_id and t_lrn == learner_id):
                return True
    overlap = Lesson.objects.filter(
        status=Lesson.Status.SCHEDULED,
        start__lt=end,
        end__gt=start,
    ).filter(
        Q(vehicle_id=vehicle_id)
        | Q(instructor_id=instructor_id)
        | (Q(learner_id=learner_id) if learner_id else Q(pk__isnull=True))
    )
    if exclude_lesson_id is not None:
        # The lesson being moved doesn't clash with itself.
        overlap = overlap.exclude(pk=exclude_lesson_id)
    if overlap.exists():
        return True
    unavail = Unavailability.objects.filter(
        active=True,
        start__lt=end,
        end__gt=start,
    ).filter(Q(vehicle_id=vehicle_id) | Q(instructor_id=instructor_id))
    return unavail.exists()


def _priority_key(lesson: Lesson, today) -> tuple:
    urgent_test = 1
    if lesson.learner is not None:
        try:
            from apps.licensing.models import LicenceRecord

            rec = LicenceRecord.objects.filter(learner=lesson.learner).first()
            if rec and rec.test_date and 0 <= (rec.test_date - today).days <= 14:
                urgent_test = 0
        except Exception:
            pass
    return (urgent_test, lesson.start)


def generate_recovery_plan(unavailability: Unavailability) -> RecoveryPlan | None:
    lessons = affected_lessons(unavailability)
    if not lessons:
        return None
    today = timezone.localdate()
    ordered = sorted(lessons, key=lambda l: _priority_key(l, today))

    with transaction.atomic():
        plan = RecoveryPlan.objects.create(
            trigger=unavailability,
            status=RecoveryPlan.Status.DRAFT,
        )
        tentative: list[tuple] = []
        for lesson in ordered:
            duration = lesson.end - lesson.start
            vtype = lesson.vehicle.vehicle_type
            insts = eligible_instructors(vtype, learner=lesson.learner)
            vehs = available_vehicles(vtype)

            # Candidate shifts on whole hours: 0, ±1h..±3h, then next 3 days at original time
            shifts: list[int] = [0]
            for m in (60, 120, 180):
                shifts.append(m)
                shifts.append(-m)
            for d in range(1, 4):
                shifts.append(d * 1440)

            found: list[dict] = []
            for shift_m in shifts:
                if len(found) >= 3:
                    break
                n_start = lesson.start + timedelta(minutes=shift_m)
                n_end = n_start + duration
                local = timezone.localtime(n_start)
                if n_start <= timezone.now() or local.hour < 6 or timezone.localtime(n_end).hour > 20:
                    continue
                for prof in insts:
                    for veh in vehs:
                        if _has_conflict(
                            n_start,
                            n_end,
                            veh.id,
                            prof.user_id,
                            lesson.learner_id,
                            tentative,
                            exclude_lesson_id=lesson.id,
                        ):
                            continue
                        familiar = (
                            lesson.learner is not None
                            and Lesson.objects.filter(
                                learner=lesson.learner, vehicle=veh, status=Lesson.Status.COMPLETED
                            ).count()
                            >= 2
                        )
                        score, reasons = _score_option(
                            same_time=(shift_m == 0),
                            same_instructor=(prof.user_id == lesson.instructor_id),
                            familiar_vehicle=familiar,
                            shift_minutes=abs(shift_m),
                        )
                        found.append(
                            {
                                "new_start": n_start,
                                "new_end": n_end,
                                "new_vehicle": veh,
                                "new_instructor": prof.user,
                                "score": score,
                                "reasons": reasons,
                            }
                        )
                        if len(found) >= 6:
                            break
                    if len(found) >= 6:
                        break

            found.sort(key=lambda item: item["score"], reverse=True)
            top = found[:3]
            for rank, item in enumerate(top, start=1):
                RecoveryOption.objects.create(
                    plan=plan,
                    lesson=lesson,
                    rank=rank,
                    new_start=item["new_start"],
                    new_end=item["new_end"],
                    new_vehicle=item["new_vehicle"],
                    new_instructor=item["new_instructor"],
                    score=item["score"],
                    reasons=item["reasons"],
                )
            if top:
                best = top[0]
                tentative.append(
                    (
                        best["new_start"],
                        best["new_end"],
                        best["new_vehicle"].id,
                        best["new_instructor"].id,
                        lesson.learner_id,
                    )
                )
        return plan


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


def approve_plan(plan: RecoveryPlan, choices: dict[str, str], actor) -> tuple[bool, list[str]]:
    """Atomically approve a RecoveryPlan. Returns (ok, stale_lesson_ids)."""
    if plan.status != RecoveryPlan.Status.DRAFT:
        raise ValueError("Only DRAFT plans can be approved.")

    stale_ids: list[str] = []
    notifications: list[tuple[list, str]] = []

    with transaction.atomic():
        for lesson_id, choice in choices.items():
            if choice == "cancel":
                continue
            opt = RecoveryOption.objects.select_for_update().filter(
                pk=choice, plan=plan, lesson_id=lesson_id
            ).first()
            if opt is None:
                stale_ids.append(str(lesson_id))
                continue
            if _has_conflict(
                opt.new_start,
                opt.new_end,
                opt.new_vehicle_id,
                opt.new_instructor_id,
                opt.lesson.learner_id,
                [],
                exclude_lesson_id=opt.lesson_id,
            ):
                opt.stale = True
                opt.save(update_fields=["stale", "updated_at"])
                stale_ids.append(str(lesson_id))

        if stale_ids:
            return False, stale_ids

        for lesson_id, choice in choices.items():
            lesson = Lesson.objects.select_for_update().select_related(
                "learner__user", "instructor"
            ).get(pk=lesson_id)
            if choice == "cancel":
                lesson.status = (
                    Lesson.Status.BREAKDOWN_AFFECTED
                    if plan.trigger.reason == Unavailability.Reason.BREAKDOWN
                    else Lesson.Status.SCHOOL_CANCELLED
                )
                lesson.save(update_fields=["status", "updated_at"])
                try:
                    from apps.lessons.credits import restore_for_school_cancel

                    restore_for_school_cancel(lesson, "Recovery plan cancellation", actor=actor)
                except Exception:
                    pass
                msg = "FirstGear: Your upcoming lesson was cancelled due to a school schedule change. Your credit has been restored."
            else:
                opt = RecoveryOption.objects.select_related("new_vehicle", "new_instructor").get(
                    pk=choice, plan=plan, lesson=lesson
                )
                opt.chosen = True
                opt.save(update_fields=["chosen", "updated_at"])
                lesson.start = opt.new_start
                lesson.end = opt.new_end
                lesson.vehicle = opt.new_vehicle
                lesson.instructor = opt.new_instructor
                lesson.status = Lesson.Status.SCHEDULED
                lesson.save(
                    update_fields=["start", "end", "vehicle", "instructor", "status", "updated_at"]
                )
                local_t = timezone.localtime(opt.new_start).strftime("%d %b, %I:%M %p")
                msg = f"FirstGear: Your lesson has been rescheduled to {local_t}."

            people = []
            if lesson.learner is not None:
                people = [lesson.learner.user, *notifiable_parents(lesson.learner)]
            if lesson.instructor:
                people.append(lesson.instructor)
            notifications.append((people, msg))

        plan.status = RecoveryPlan.Status.APPROVED
        plan.approved_by = actor
        plan.approved_at = timezone.now()
        plan.choices_json = choices
        plan.save(update_fields=["status", "approved_by", "approved_at", "choices_json", "updated_at"])

        transaction.on_commit(
            lambda: [notify_users(ps, m, subject="Change to your lesson") for ps, m in notifications]
        )
    return True, []
