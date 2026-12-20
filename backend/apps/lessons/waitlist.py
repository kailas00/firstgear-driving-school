"""Waitlist: when a full day frees up, the first learner waiting is booked by itself."""

import logging
from datetime import datetime

from django.db import transaction
from django.utils import timezone

from apps.notifications.senders import notify_user

from .models import WaitlistEntry

MAX_WAITING_PER_LEARNER = 3
logger = logging.getLogger(__name__)


def fill_from_waitlist(on_date, *, now=None) -> list:
    """Book waiting learners into any free time on that day, first come first served."""
    from .booking import book_lesson
    from .slots import find_slots

    now = now or timezone.now()
    booked = []
    if on_date < timezone.localdate():
        return booked
    for entry in WaitlistEntry.objects.select_related("learner__user").filter(
        on_date=on_date, status=WaitlistEntry.Status.WAITING
    ):
        for slot in find_slots(on_date, entry.vehicle_type, entry.learner, hours=entry.hours, now=now):
            start = datetime.fromisoformat(slot["start"])
            if not entry.from_hour <= timezone.localtime(start).hour <= entry.to_hour - entry.hours:
                continue
            try:
                with transaction.atomic():
                    lesson = book_lesson(entry.learner, start, entry.vehicle_type, hours=entry.hours, now=now)
                    entry.status = WaitlistEntry.Status.BOOKED
                    entry.lesson = lesson
                    entry.save(update_fields=["status", "lesson", "updated_at"])
            except Exception:  # SlotTaken, InsufficientCredits, anything: skip, never break the caller
                logger.info("Waitlist entry %s not booked at %s", entry.id, start, exc_info=True)
                continue
            when = timezone.localtime(start).strftime("%d %b, %I:%M %p")
            notify_user(
                entry.learner.user,
                f"FirstGear: A time opened up. You're booked for {when}.",
                subject="A time opened up",
            )
            booked.append(lesson)
            break
    return booked


def expire_old(now=None) -> int:
    now = now or timezone.now()
    return WaitlistEntry.objects.filter(
        status=WaitlistEntry.Status.WAITING, on_date__lt=timezone.localdate(now)
    ).update(status=WaitlistEntry.Status.EXPIRED)
