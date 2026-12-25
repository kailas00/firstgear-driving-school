from datetime import date, datetime, timedelta

from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.utils import timezone

from apps.accounts.models import User
from apps.lessons.models import Lesson
from apps.notifications.senders import notify_contact

from .models import Activity, Enquiry, TrialRequest, TrialWindow
from .pipeline import TransitionError, change_status

VERDICTS = ("READY_TO_ENROL", "NEEDS_MORE_TIME", "NOT_INTERESTED")

HORIZON_DAYS = 7
HELD_STATUSES = (
    TrialRequest.Status.REQUESTED,
    TrialRequest.Status.CONFIRMED,
)


class TrialFull(ValueError):
    """Raised when a trial window has no remaining capacity for the chosen date."""


class OutsideHorizon(ValueError):
    """Raised when a requested trial date is outside the booking horizon or window schedule."""


class InvalidAssignment(ValueError):
    """Raised when confirming a trial with an invalid instructor or vehicle."""


class SlotTaken(InvalidAssignment):
    """Raised when the instructor or vehicle already has a lesson at that time."""


def available_slots(vehicle_type: str, today: date | None = None) -> list[dict]:
    if today is None:
        today = timezone.localdate()

    dates = [today + timedelta(days=i) for i in range(HORIZON_DAYS)]
    weekdays = {d.weekday() for d in dates}

    windows = list(
        TrialWindow.objects.filter(
            is_active=True,
            vehicle_type=vehicle_type,
        ).filter(
            Q(weekday__in=weekdays) | Q(date__in=dates)
        )
    )
    if not windows:
        return []

    held_counts = {
        (row["window_id"], row["date"]): row["total"]
        for row in TrialRequest.objects.filter(
            window__in=windows,
            date__in=dates,
            status__in=HELD_STATUSES,
        )
        .values("window_id", "date")
        .annotate(total=Count("id"))
    }

    slots: list[dict] = []
    for d in dates:
        for w in windows:
            matches = (w.date == d) if w.date is not None else (w.weekday == d.weekday())
            if not matches:
                continue
            held = held_counts.get((w.id, d), 0)
            slots.append(
                {
                    "window_id": str(w.id),
                    "date": d.isoformat(),
                    "start_time": w.start_time.strftime("%H:%M"),
                    "available": held < w.capacity,
                }
            )

    slots.sort(key=lambda item: (item["date"], item["start_time"]))
    return slots


def _validate_window_and_date(window: TrialWindow, on_date: date, today: date) -> None:
    if not window.is_active:
        raise OutsideHorizon("This trial window is no longer active.")
    last_date = today + timedelta(days=HORIZON_DAYS - 1)
    if on_date < today or on_date > last_date:
        raise OutsideHorizon(
            f"Trial date must be between {today.isoformat()} and {last_date.isoformat()}."
        )
    if window.date is not None:
        if window.date != on_date:
            raise OutsideHorizon("Selected date does not match this trial window.")
    elif window.weekday != on_date.weekday():
        raise OutsideHorizon("Selected date does not match this trial window weekday.")


def request_trial(
    enquiry: Enquiry,
    window: TrialWindow,
    on_date: date,
    *,
    actor=None,
    today: date | None = None,
) -> TrialRequest:
    if today is None:
        today = timezone.localdate()

    with transaction.atomic():
        locked_window = TrialWindow.objects.select_for_update().get(pk=window.pk)
        _validate_window_and_date(locked_window, on_date, today)

        held = TrialRequest.objects.filter(
            window=locked_window,
            date=on_date,
            status__in=HELD_STATUSES,
        ).count()
        if held >= locked_window.capacity:
            raise TrialFull("That time just filled up. Please pick another.")

        trial_req = TrialRequest.objects.create(
            enquiry=enquiry,
            window=locked_window,
            date=on_date,
            status=TrialRequest.Status.REQUESTED,
        )

        if enquiry.status in (Enquiry.Status.NEW, Enquiry.Status.CONTACTED):
            try:
                change_status(enquiry, Enquiry.Status.TRIAL_REQUESTED, actor=actor)
            except TransitionError:
                pass

        Activity.objects.create(
            enquiry=enquiry,
            kind=Activity.Kind.TRIAL_EVENT,
            summary=(
                f"Trial requested for {on_date.isoformat()} "
                f"{locked_window.start_time:%H:%M} ({locked_window.vehicle_type})"
            ),
            actor=actor,
        )
        return trial_req


def decline(trial_request: TrialRequest, *, actor=None, reason: str = "") -> None:
    with transaction.atomic():
        trial_request.status = TrialRequest.Status.DECLINED
        trial_request.decline_reason = reason
        trial_request.save(update_fields=["status", "decline_reason", "updated_at"])
        summary = f"Trial request declined for {trial_request.date.isoformat()}"
        if reason:
            summary = f"{summary}: {reason}"
        Activity.objects.create(
            enquiry=trial_request.enquiry,
            kind=Activity.Kind.TRIAL_EVENT,
            summary=summary,
            actor=actor,
        )


def cancel(trial_request: TrialRequest, *, actor=None) -> None:
    with transaction.atomic():
        trial_request.status = TrialRequest.Status.CANCELLED
        trial_request.save(update_fields=["status", "updated_at"])
        Activity.objects.create(
            enquiry=trial_request.enquiry,
            kind=Activity.Kind.TRIAL_EVENT,
            summary=f"Trial request cancelled for {trial_request.date.isoformat()}",
            actor=actor,
        )


def _check_free(instructor, vehicle, start, end) -> None:
    """Trials follow the same timetable rules as paid lessons."""
    from apps.lessons.timetable import INSTRUCTOR, VEHICLE, Timetable, shift_covers

    table = Timetable(start, end)
    profile = next((p for p in table.profiles if p.user_id == instructor.id), None)
    if profile is None:
        raise InvalidAssignment("This instructor isn't taking lessons.")
    problem = table.instructor_mismatch(profile, vehicle.vehicle_type)
    if problem:
        raise InvalidAssignment(problem)
    if not shift_covers(profile.shift, start, end):
        raise InvalidAssignment("That time is outside this instructor's shift.")
    if vehicle.id not in {v.id for v in table.vehicles}:
        raise InvalidAssignment("That vehicle is off the road.")
    if not (
        table.is_free(INSTRUCTOR, instructor.id, start, end) and table.is_free(VEHICLE, vehicle.id, start, end)
    ):
        raise SlotTaken(
            "That vehicle or instructor already has a lesson at this time. "
            "Pick another vehicle or instructor."
        )


def confirm(
    trial_request: TrialRequest,
    *,
    instructor,
    vehicle,
    actor=None,
) -> Lesson:
    if instructor.role != User.Role.INSTRUCTOR:
        raise InvalidAssignment("Selected user is not an instructor.")
    if vehicle.vehicle_type != trial_request.window.vehicle_type:
        raise InvalidAssignment(
            f"Vehicle must be a {trial_request.window.vehicle_type.lower()}."
        )
    from apps.lessons.timetable import lock_timetable

    with transaction.atomic():
        lock_timetable()
        locked = TrialRequest.objects.select_for_update().get(pk=trial_request.pk)
        if locked.status != TrialRequest.Status.REQUESTED:
            raise InvalidAssignment("Only requested trials can be confirmed.")
        trial_request.status = locked.status
        enquiry = trial_request.enquiry
        tz = timezone.get_current_timezone()
        start = timezone.make_aware(
            datetime.combine(trial_request.date, trial_request.window.start_time),
            tz,
        )
        minutes = (
            enquiry.course_interest.lesson_minutes
            if enquiry.course_interest_id is not None
            else 45
        )
        end = start + timedelta(minutes=minutes)
        _check_free(instructor, vehicle, start, end)

        try:
            with transaction.atomic():
                lesson = Lesson.objects.create(
                    enquiry=enquiry,
                    instructor=instructor,
                    vehicle=vehicle,
                    start=start,
                    end=end,
                    kind=Lesson.Kind.TRIAL,
                    status=Lesson.Status.SCHEDULED,
                    pickup_required=bool(enquiry.pickup_address),
                    pickup_address=enquiry.pickup_address,
                )
        except IntegrityError as exc:
            if "overlapping" in str(exc):
                raise SlotTaken(
                    "That vehicle or instructor already has a lesson at this time. "
                    "Pick another vehicle or instructor."
                ) from exc
            raise

        trial_request.status = TrialRequest.Status.CONFIRMED
        trial_request.confirmed_lesson = lesson
        trial_request.confirmed_by = actor
        trial_request.save(
            update_fields=["status", "confirmed_lesson", "confirmed_by", "updated_at"]
        )

        if enquiry.status in (
            Enquiry.Status.NEW,
            Enquiry.Status.CONTACTED,
            Enquiry.Status.TRIAL_REQUESTED,
        ):
            try:
                change_status(enquiry, Enquiry.Status.TRIAL_BOOKED, actor=actor)
            except TransitionError:
                pass

        if enquiry.first_contacted_at is None:
            enquiry.first_contacted_at = timezone.now()
            enquiry.save(update_fields=["first_contacted_at", "updated_at"])

        instructor_name = instructor.get_full_name() or instructor.username
        Activity.objects.create(
            enquiry=enquiry,
            kind=Activity.Kind.TRIAL_EVENT,
            summary=(
                f"Trial confirmed for {trial_request.date.isoformat()} "
                f"{trial_request.window.start_time:%H:%M} with {instructor_name} ({vehicle.name})"
            ),
            actor=actor,
        )

        msg = (
            f"Hi {enquiry.contact.name}, your FirstGear trial lesson is confirmed "
            f"for {trial_request.date.isoformat()} at {trial_request.window.start_time:%H:%M}. "
            f"Instructor: {instructor_name}."
        )
        contact_email = enquiry.contact.email
        if contact_email:
            transaction.on_commit(
                lambda: notify_contact(contact_email, "FirstGear: " + msg, subject="Your trial lesson is confirmed")
            )
        return lesson


def book_by_staff(
    enquiry: Enquiry,
    window: TrialWindow,
    on_date: date,
    *,
    instructor,
    vehicle,
    actor=None,
    today: date | None = None,
) -> Lesson:
    from apps.lessons.timetable import lock_timetable

    with transaction.atomic():
        lock_timetable()
        trial_req = request_trial(
            enquiry,
            window,
            on_date,
            actor=actor,
            today=today,
        )
        return confirm(
            trial_req,
            instructor=instructor,
            vehicle=vehicle,
            actor=actor,
        )


def mark_done(
    lesson: Lesson,
    *,
    verdict: str,
    note: str = "",
    actor=None,
) -> None:
    if verdict not in VERDICTS:
        raise ValueError(f"Invalid verdict: {verdict}")
    if lesson.kind != Lesson.Kind.TRIAL:
        raise ValueError("Only trial lessons can be marked done here.")

    with transaction.atomic():
        locked = Lesson.objects.select_for_update().get(pk=lesson.pk)
        if locked.status != Lesson.Status.SCHEDULED:
            raise ValueError("Only scheduled trial lessons can be marked done.")
        if timezone.localtime(locked.start).date() > timezone.localdate():
            raise ValueError("A trial lesson cannot be marked done before its scheduled date.")
        lesson.status = Lesson.Status.COMPLETED
        lesson.save(update_fields=["status", "updated_at"])

        enquiry = lesson.enquiry
        if enquiry is not None:
            if enquiry.status in (
                Enquiry.Status.NEW,
                Enquiry.Status.CONTACTED,
                Enquiry.Status.TRIAL_REQUESTED,
                Enquiry.Status.TRIAL_BOOKED,
            ):
                try:
                    change_status(enquiry, Enquiry.Status.TRIAL_DONE, actor=actor)
                except TransitionError:
                    pass
            summary = f"Trial completed — verdict: {verdict}"
            if note:
                summary = f"{summary}. {note}"
            Activity.objects.create(
                enquiry=enquiry,
                kind=Activity.Kind.TRIAL_EVENT,
                summary=summary,
                actor=actor,
            )
