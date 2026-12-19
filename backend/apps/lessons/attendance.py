import hashlib
import hmac
import logging
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from apps.learners.access import notifiable_parents
from apps.notifications.senders import send_quietly

from .credits import balance, consume, restore_for_school_cancel
from .models import CreditEntry, Lesson

logger = logging.getLogger(__name__)

PIN_MAX_ATTEMPTS = 5
PIN_LOCK_SECONDS = 600
START_WINDOW_BEFORE = timedelta(minutes=15)


def derive_attendance_pin(lesson_id: str, lesson_date_iso: str) -> str:
    """Derive a 4-digit attendance PIN from HMAC-SHA256(SECRET_KEY, lesson_id + date)."""
    msg = f"{lesson_id}:{lesson_date_iso}".encode("utf-8")
    digest = hmac.new(settings.SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).digest()
    value = int.from_bytes(digest[:4], "big") % 10000
    return f"{value:04d}"


def lesson_pin(lesson: Lesson) -> str:
    local_date = timezone.localtime(lesson.start).date().isoformat()
    return derive_attendance_pin(str(lesson.id), local_date)


def _pin_fail_key(lesson_id) -> str:
    return f"lesson_pin_fail:{lesson_id}"


def _pin_lock_key(lesson_id) -> str:
    return f"lesson_pin_lock:{lesson_id}"


def format_class_count_message(
    *,
    first_name: str,
    completed: int,
    total: int,
    remaining: int,
    next_lesson_label: str = "to be scheduled",
) -> str:
    return (
        f"FirstGear Update: {first_name} has completed Class {completed}/{total}. "
        f"Remaining lessons: {remaining}. Next lesson: {next_lesson_label}."
    )


def start_lesson_with_pin(lesson: Lesson, *, actor, pin: str, now=None) -> Lesson:
    if now is None:
        now = timezone.now()
    if lesson.instructor_id != actor.id:
        raise PermissionError("Only the assigned instructor can start this lesson.")
    if lesson.status != Lesson.Status.SCHEDULED:
        raise ValueError("Only scheduled lessons can be started.")
    if now < lesson.start - START_WINDOW_BEFORE or now > lesson.end:
        raise ValueError("Lesson can only be started from 15 minutes before start until lesson end.")
    if cache.get(_pin_lock_key(lesson.id)):
        raise ValueError("Too many wrong PIN attempts. Lesson start is locked for 10 minutes.")

    expected = lesson_pin(lesson)
    if not isinstance(pin, str) or not hmac.compare_digest(pin.strip(), expected):
        fails = int(cache.get(_pin_fail_key(lesson.id), 0)) + 1
        cache.set(_pin_fail_key(lesson.id), fails, timeout=PIN_LOCK_SECONDS)
        if fails >= PIN_MAX_ATTEMPTS:
            cache.set(_pin_lock_key(lesson.id), True, timeout=PIN_LOCK_SECONDS)
        raise ValueError("Invalid attendance PIN.")

    cache.delete(_pin_fail_key(lesson.id))
    lesson.started_at = now
    lesson.status = Lesson.Status.ATTENDED
    lesson.save(update_fields=["started_at", "status", "updated_at"])
    return lesson


def send_class_count_update(lesson: Lesson) -> None:
    if lesson.learner is None or lesson.enrollment is None:
        return
    try:
        bal = balance(lesson.enrollment, CreditEntry.CreditType.LESSON)
        next_lesson = (
            Lesson.objects.filter(
                learner=lesson.learner,
                status=Lesson.Status.SCHEDULED,
                start__gt=timezone.now(),
            )
            .order_by("start")
            .first()
        )
        next_label = (
            timezone.localtime(next_lesson.start).strftime("%d %b, %I:%M %p")
            if next_lesson is not None
            else "to be scheduled"
        )
        first_name = lesson.learner.user.first_name or lesson.learner.user.username
        msg = format_class_count_message(
            first_name=first_name,
            completed=bal["completed"],
            total=lesson.enrollment.lessons_total,
            remaining=bal["available"],
            next_lesson_label=next_label,
        )
        phones: list[str] = []
        if lesson.learner.user.phone:
            phones.append(lesson.learner.user.phone)
        for parent in notifiable_parents(lesson.learner):
            if parent.phone and parent.phone not in phones:
                phones.append(parent.phone)
        for phone in phones:
            send_quietly(phone, msg)
    except Exception:
        logger.exception("Failed sending class-count update for lesson %s", lesson.id)


def complete_lesson_with_credits(lesson: Lesson, *, actor, now=None) -> Lesson:
    if now is None:
        now = timezone.now()
    if lesson.instructor_id != actor.id:
        raise PermissionError("Only the assigned instructor can complete this lesson.")
    if lesson.status not in (Lesson.Status.SCHEDULED, Lesson.Status.ATTENDED):
        raise ValueError("Lesson cannot be completed in its current status.")

    planned_minutes = max(int((lesson.end - lesson.start).total_seconds() // 60), 1)
    start_ref = lesson.started_at or lesson.start
    delivered = max(int((now - start_ref).total_seconds() // 60), 0)
    threshold_pct = getattr(settings, "PARTIAL_LESSON_THRESHOLD_PERCENT", 50)
    is_partial = (delivered * 100) < (planned_minutes * threshold_pct)

    with transaction.atomic():
        lesson.actual_end = now
        lesson.delivered_minutes = delivered
        lesson.needs_makeup = is_partial
        lesson.status = Lesson.Status.COMPLETED
        lesson.save(
            update_fields=["actual_end", "delivered_minutes", "needs_makeup", "status", "updated_at"]
        )
        if is_partial:
            restore_for_school_cancel(lesson, "Shortfall lesson below threshold", actor=actor)
        else:
            consume(lesson, actor=actor)
        transaction.on_commit(lambda: send_class_count_update(lesson))
    return lesson
