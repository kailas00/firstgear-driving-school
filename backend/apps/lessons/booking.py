from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Avg
from django.utils import timezone

from apps.accounts.models import User
from apps.fleet.models import Vehicle
from apps.learners.access import notifiable_parents
from apps.learners.models import Enrollment
from apps.notifications.senders import notify_users

from .models import Lesson, LessonReport, SkillRating
from .slots import MAX_HOURS, MIN_HOURS, lesson_hours
from .timetable import INSTRUCTOR, VEHICLE, Timetable, last_pairing, lock_timetable, shift_covers, within_opening_hours

EXTRA_LESSON_FEE_PAISE = 45000  # per hour, for a learner with no course to take the price from
LATE_CANCEL_WINDOW = timedelta(hours=3)
COUNTED_STATUSES = (
    Lesson.Status.COMPLETED,
    Lesson.Status.NO_SHOW,
    Lesson.Status.LATE_CANCELLED,
)


class SlotTaken(ValueError):
    """Raised when the database rejects a lesson due to instructor or vehicle overlap."""


class BookingError(ValueError):
    """Raised when booking, cancellation, or reporting violates domain rules."""


def hours_used(enrollment: Enrollment, statuses=COUNTED_STATUSES) -> int:
    return sum(
        lesson_hours(start, end)
        for start, end in Lesson.objects.filter(enrollment=enrollment, status__in=statuses)
        .exclude(kind=Lesson.Kind.EXTRA)
        .values_list("start", "end")
    )


def sync_enrollment_used(enrollment: Enrollment) -> int:
    """Course hours used up (done, missed or cancelled late). Stored in lessons_used."""
    used = hours_used(enrollment)
    if enrollment.lessons_used != used:
        enrollment.lessons_used = used
        enrollment.save(update_fields=["lessons_used", "updated_at"])
    return used


def _course_to_use(learner, vehicle_type: str) -> Enrollment | None:
    """The newest course for this vehicle that still has hours, or just the newest."""
    active = list(
        Enrollment.objects.filter(
            learner=learner, status=Enrollment.Status.ACTIVE, course__vehicle_type=vehicle_type
        ).order_by("-start_date", "-created_at")
    )
    taken = COUNTED_STATUSES + (Lesson.Status.SCHEDULED,)
    return next((e for e in active if hours_used(e, taken) < e.lessons_total), active[0] if active else None)


def _resolve_enrollment(
    learner, kind: str, vehicle_type: str, explicit_enrollment=None, hours: int = MIN_HOURS
) -> tuple[Enrollment | None, int]:
    enrollment = explicit_enrollment or _course_to_use(learner, vehicle_type)
    if kind == Lesson.Kind.REGULAR:
        if enrollment is None:
            raise BookingError(f"This learner has no active {vehicle_type.lower()} course.")
        sync_enrollment_used(enrollment)
        booked = hours_used(enrollment, statuses=COUNTED_STATUSES + (Lesson.Status.SCHEDULED,))
        left = enrollment.lessons_total - booked
        if left <= 0:
            price = enrollment.course.extra_lesson_price_paise // 100
            raise BookingError(f"All course hours are used up. Book extra hours (Rs. {price} an hour).")
        if hours > left:
            raise BookingError(f"Only {left} course hour{'s' if left != 1 else ''} left. Pick a shorter session.")
        return enrollment, 0
    if kind == Lesson.Kind.EXTRA:
        per_hour = enrollment.course.extra_lesson_price_paise if enrollment else EXTRA_LESSON_FEE_PAISE
        return enrollment, per_hour * hours
    return enrollment, 0


def _check_learner_may_buy_extra(learner, enrollment: Enrollment | None) -> None:
    """Extra hours are billed after booking, so a learner may owe for one at a time. Staff can book more."""
    from apps.billing.models import Invoice

    if enrollment is None:
        raise BookingError("Choose and pay for a course first. Extra hours come after it.")
    left = enrollment.lessons_total - hours_used(enrollment, COUNTED_STATUSES + (Lesson.Status.SCHEDULED,))
    if left > 0:
        raise BookingError(f"You still have {left} course hour{'s' if left != 1 else ''}. Use those first.")
    owed = Invoice.objects.filter(learner=learner, lesson__isnull=False).exclude(
        status__in=[Invoice.Status.PAID, Invoice.Status.VOID]
    )
    if owed.exists():
        raise BookingError("Pay the bill for your last extra hours first. You'll find it under Fees.")


def book_lesson(
    learner,
    start,
    vehicle_type: str,
    *,
    actor=None,
    instructor=None,
    vehicle=None,
    kind: str = Lesson.Kind.REGULAR,
    enrollment=None,
    pickup_required: bool = False,
    pickup_address: str = "",
    hours: int = MIN_HOURS,
    now=None,
) -> Lesson:
    if now is None:
        now = timezone.now()
    if start <= now:
        raise BookingError("Cannot book a lesson in the past.")
    if not MIN_HOURS <= hours <= MAX_HOURS:
        raise BookingError(f"A session can be {MIN_HOURS} to {MAX_HOURS} hours long.")

    end = start + timedelta(hours=hours)
    if not within_opening_hours(start, end):
        raise BookingError("Lessons run between 6 am and 8 pm. Pick a time inside those hours.")

    with transaction.atomic():
        # Everything below is checked under this lock, so a double click or two open
        # tabs can't spend the same course hour twice.
        lock_timetable()
        resolved_enrollment, extra_fee = _resolve_enrollment(learner, kind, vehicle_type, enrollment, hours)
        if kind == Lesson.Kind.EXTRA and actor is not None and actor.role == User.Role.LEARNER:
            _check_learner_may_buy_extra(learner, resolved_enrollment)
        table = Timetable(start, end)
        if not table.learner_free(learner, start, end):
            raise SlotTaken("This learner already has a lesson at that time.")
        last_instructor, last_vehicle = last_pairing(learner)
        profile = _pick_instructor(table, instructor, vehicle_type, learner, start, end, last_instructor)
        vehicle = _pick_vehicle(table, vehicle, vehicle_type, profile, start, end, last_vehicle)
        return _create_lesson(
            learner, resolved_enrollment, profile.user, vehicle, start, end, kind, extra_fee,
            pickup_required, pickup_address, actor,
        )


def _pick_instructor(table, wanted, vehicle_type, learner, start, end, last_instructor):
    if wanted is None:
        free = table.free_instructors(vehicle_type, start, end, learner)
        if not free:
            raise SlotTaken("No free instructor available for that slot.")
        return table.rank_instructors(free, start, last_instructor)[0]
    profile = next((p for p in table.profiles if p.user_id == wanted.id), None)
    if profile is None:
        raise BookingError("This instructor isn't taking lessons.")
    problem = table.instructor_mismatch(profile, vehicle_type, learner)
    if problem:
        raise BookingError(problem)
    if not shift_covers(profile.shift, start, end):
        raise BookingError("That time is outside this instructor's shift.")
    if not table.is_free(INSTRUCTOR, profile.user_id, start, end):
        raise SlotTaken("This instructor is busy or on leave at that time.")
    return profile


def _pick_vehicle(table, wanted, vehicle_type, profile, start, end, last_vehicle):
    if wanted is None:
        free = table.free_vehicles(vehicle_type, start, end)
        if not free:
            raise SlotTaken("No available vehicle for that slot.")
        return table.rank_vehicles(free, profile, last_vehicle)[0]
    if wanted.vehicle_type != vehicle_type:
        raise BookingError(f"{wanted.name} is not a {vehicle_type.lower()}.")
    if wanted.id not in {v.id for v in table.vehicles}:
        raise BookingError("Selected vehicle is not available.")
    if not table.is_free(VEHICLE, wanted.id, start, end):
        raise SlotTaken("This vehicle is booked or in service at that time.")
    return wanted


def _create_lesson(
    learner, enrollment, instructor, vehicle, start, end, kind, extra_fee, pickup_required, pickup_address, actor
) -> Lesson:
    try:
        with transaction.atomic():
            lesson = Lesson.objects.create(
                learner=learner,
                enrollment=enrollment,
                instructor=instructor,
                vehicle=vehicle,
                start=start,
                end=end,
                kind=kind,
                status=Lesson.Status.SCHEDULED,
                extra_fee_paise=extra_fee,
                pickup_required=pickup_required,
                pickup_address=pickup_address or learner.pickup_address,
            )
            if lesson.kind == Lesson.Kind.REGULAR and enrollment is not None:
                from .credits import CreditEntry, reserve

                if CreditEntry.objects.filter(
                    enrollment=enrollment, kind=CreditEntry.Kind.GRANT
                ).exists():
                    reserve(lesson, actor=actor)
            if lesson.kind == Lesson.Kind.EXTRA:
                from apps.billing.services import bill_extra_hours

                bill_extra_hours(lesson, actor=actor)
            if lesson.learner is not None:
                local_s = timezone.localtime(lesson.start)
                msg = (
                    f"FirstGear: Lesson booked for {local_s.strftime('%d %b')} "
                    f"at {local_s.strftime('%I:%M %p').lstrip('0')}."
                )
                people = [lesson.learner.user, *notifiable_parents(lesson.learner)]
                transaction.on_commit(
                    lambda ps=people, m=msg: notify_users(ps, m, subject="Your lesson is booked")
                )
            return lesson
    except IntegrityError as exc:
        raise SlotTaken("That slot is already taken.") from exc


def cancel_lesson(lesson: Lesson, *, actor=None, now=None) -> Lesson:
    from .credits import forfeit, release
    from .waitlist import fill_from_waitlist

    now = now or timezone.now()
    with transaction.atomic():
        # Lock the row so pressing cancel twice can't return the hours twice.
        locked = Lesson.objects.select_for_update().get(pk=lesson.pk)
        if locked.status != Lesson.Status.SCHEDULED:
            raise BookingError("Only scheduled lessons can be cancelled.")
        is_late = (locked.start - now) < LATE_CANCEL_WINDOW
        locked.status = Lesson.Status.LATE_CANCELLED if is_late else Lesson.Status.CANCELLED
        locked.save(update_fields=["status", "updated_at"])
        if locked.kind != Lesson.Kind.TRIAL and locked.enrollment is not None:
            if is_late:
                forfeit(locked, "Cancelled within cutoff window", actor=actor)
            else:
                release(locked, "Cancelled before cutoff window", actor=actor)
        if locked.kind == Lesson.Kind.EXTRA and not is_late:
            from apps.billing.services import void_extra_hours_bill

            void_extra_hours_bill(locked, actor=actor)
        if locked.enrollment is not None:
            sync_enrollment_used(locked.enrollment)
        # The freed time goes to the first learner waiting for that day.
        day = timezone.localtime(locked.start).date()
        transaction.on_commit(lambda: fill_from_waitlist(day), robust=True)
    lesson.refresh_from_db()
    return lesson


def start_lesson(lesson: Lesson, *, actor, now=None) -> Lesson:
    if now is None:
        now = timezone.now()
    if lesson.instructor_id != actor.id:
        raise PermissionError("Only the assigned instructor can start this lesson.")
    if lesson.status != Lesson.Status.SCHEDULED:
        raise BookingError("Only scheduled lessons can be started.")
    lesson.started_at = now
    lesson.save(update_fields=["started_at", "updated_at"])
    return lesson


def mark_no_show(lesson: Lesson, *, actor, now=None) -> Lesson:
    if now is None:
        now = timezone.now()
    original = lesson
    if actor.role == User.Role.INSTRUCTOR and lesson.instructor_id != actor.id:
        raise PermissionError("Only the assigned instructor or staff can mark no-show.")
    if actor.role not in (User.Role.INSTRUCTOR, User.Role.STAFF, User.Role.OWNER):
        raise PermissionError("You do not have permission to mark no-show.")
    with transaction.atomic():
        # Lock the row so two people cannot mark (and bill) the same lesson twice.
        lesson = Lesson.objects.select_for_update().get(pk=lesson.pk)
        if lesson.status != Lesson.Status.SCHEDULED or lesson.started_at is not None:
            raise BookingError("Only scheduled lessons can be marked as no-show.")
        if now < lesson.start:
            raise BookingError("A no-show can only be marked once the lesson time has started.")
        lesson.status = Lesson.Status.NO_SHOW
        lesson.save(update_fields=["status", "updated_at"])
        if lesson.kind != Lesson.Kind.TRIAL and lesson.enrollment is not None:
            from .credits import forfeit

            forfeit(lesson, "Learner no-show", actor=actor)
        if lesson.enrollment is not None:
            sync_enrollment_used(lesson.enrollment)
        if lesson.learner is not None:
            local_s = timezone.localtime(lesson.start)
            msg = (
                f"FirstGear: Missed lesson on {local_s.strftime('%d %b')} "
                f"at {local_s.strftime('%I:%M %p').lstrip('0')} was marked No Show."
            )
            people = [lesson.learner.user, *notifiable_parents(lesson.learner)]
            transaction.on_commit(
                lambda ps=people, m=msg: notify_users(ps, m, subject="Missed lesson")
            )
    original.refresh_from_db()
    return original


def submit_report(
    lesson: Lesson,
    *,
    written_by,
    notes: str = "",
    ratings: list[dict] | None = None,
    today=None,
) -> LessonReport:
    if today is None:
        today = timezone.localdate()
    if lesson.instructor_id != written_by.id:
        raise PermissionError("Only the assigned instructor can report this lesson.")
    if timezone.localtime(lesson.start).date() > today:
        raise BookingError("Cannot submit a report for a future lesson.")
    if LessonReport.objects.filter(lesson=lesson).exists():
        raise BookingError("A report has already been submitted for this lesson.")
    if lesson.status not in (Lesson.Status.SCHEDULED, Lesson.Status.ATTENDED):
        raise BookingError("This lesson didn't take place, so it can't have a report.")

    with transaction.atomic():
        report = LessonReport.objects.create(
            lesson=lesson,
            notes=notes,
            written_by=written_by,
        )
        for item in ratings or []:
            skill = item["skill"]
            score = int(item["score"])
            if score < 1 or score > 5:
                raise BookingError("Skill rating score must be between 1 and 5.")
            SkillRating.objects.create(report=report, skill=skill, score=score)
        lesson.status = Lesson.Status.COMPLETED
        lesson.save(update_fields=["status", "updated_at"])
        if lesson.kind != Lesson.Kind.TRIAL and lesson.enrollment is not None:
            from .credits import consume

            consume(lesson, actor=written_by)
        if lesson.enrollment is not None:
            sync_enrollment_used(lesson.enrollment)
        return report


def _open_course_request(learner) -> str:
    """Name of the course this learner asked to join and staff haven't handled yet."""
    from apps.crm.models import Enquiry

    phone = getattr(learner.user, "phone", None)
    if not phone:
        return ""
    open_statuses = [
        Enquiry.Status.NEW,
        Enquiry.Status.CONTACTED,
        Enquiry.Status.TRIAL_REQUESTED,
        Enquiry.Status.TRIAL_BOOKED,
        Enquiry.Status.TRIAL_DONE,
    ]
    enq = (
        Enquiry.objects.filter(contact__phone=phone, status__in=open_statuses)
        .select_related("course_interest")
        .order_by("-created_at")
        .first()
    )
    if enq is None:
        return ""
    return enq.course_interest.name if enq.course_interest_id else "a course"


def course_hours(learner) -> list[dict]:
    """Hours on each course the learner is taking. `left` already takes off lessons booked for later."""
    rows = []
    for e in (
        Enrollment.objects.filter(learner=learner, status=Enrollment.Status.ACTIVE)
        .select_related("course")
        .order_by("-start_date", "-created_at")
    ):
        used = hours_used(e)
        booked = hours_used(e, statuses=(Lesson.Status.SCHEDULED,))
        rows.append(
            {
                "name": e.course.name,
                "vehicle_type": e.course.vehicle_type,
                "total": e.lessons_total,
                "used": used,
                "booked": booked,
                "left": max(0, e.lessons_total - used - booked),
                "extra_hour_paise": e.course.extra_lesson_price_paise,
            }
        )
    return rows


def learner_progress(learner) -> dict:
    averages = list(
        SkillRating.objects.filter(report__lesson__learner=learner)
        .values("skill")
        .annotate(avg_score=Avg("score"))
        .order_by("skill")
    )
    enrollment = (
        Enrollment.objects.filter(learner=learner, status=Enrollment.Status.ACTIVE)
        .order_by("-start_date")
        .first()
    )
    lessons_used = sync_enrollment_used(enrollment) if enrollment is not None else 0
    lessons_total = enrollment.lessons_total if enrollment is not None else 0
    course_pending = None
    if enrollment is None:
        from apps.learners.purchase import pending_summary

        pend = pending_summary(learner)
        if pend is not None:
            course_pending = {
                "course_name": pend["course_name"],
                "invoice_id": pend["invoice_id"],
                "due_now_paise": pend["due_now_paise"],
            }
    return {
        "learner_id": str(learner.id),
        "course_pending": course_pending,
        "lessons_used": lessons_used,
        "lessons_total": lessons_total,
        "has_course": enrollment is not None,
        "course_requested": _open_course_request(learner) if enrollment is None else "",
        "course_name": enrollment.course.name if enrollment is not None else "",
        "courses": course_hours(learner),
        "skills": [
            {"skill": row["skill"], "avg_score": round(float(row["avg_score"]), 2)}
            for row in averages
        ],
    }
