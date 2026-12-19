import logging
from datetime import date, timedelta

from django.utils import timezone

from apps.learners.models import ParentLink
from apps.lessons.models import Lesson
from apps.notifications.senders import get_sender

from .models import ReminderSent

logger = logging.getLogger(__name__)


def _is_under_18(dob: date | None, today: date) -> bool:
    if dob is None:
        return False
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    return age < 18


def _recipients_for_lesson(lesson: Lesson, today: date) -> list[str]:
    phones: list[str] = []
    if lesson.learner is not None:
        if lesson.learner.user.phone:
            phones.append(lesson.learner.user.phone)
        if _is_under_18(lesson.learner.date_of_birth, today):
            for link in ParentLink.objects.filter(learner=lesson.learner).select_related("parent"):
                if link.parent.phone and link.parent.phone not in phones:
                    phones.append(link.parent.phone)
    elif lesson.enquiry is not None and lesson.enquiry.contact.phone:
        phones.append(lesson.enquiry.contact.phone)
    return phones


def _message_text(lesson: Lesson, kind: str) -> str:
    local_start = timezone.localtime(lesson.start)
    time_str = local_start.strftime("%I:%M %p").lstrip("0")
    if kind == ReminderSent.Kind.H24:
        first_name = lesson.instructor.first_name or lesson.instructor.username
        return (
            f"Reminder: your FirstGear lesson is tomorrow at {time_str} "
            f"with {first_name}. Reply here if you need to change it."
        )
    return (
        f"Your FirstGear lesson starts at {time_str}. "
        "Please be ready at your pickup point."
    )


def send_due_reminders(now=None) -> dict:
    if now is None:
        now = timezone.now()
    today = timezone.localtime(now).date()
    sender = get_sender()

    windows = (
        (ReminderSent.Kind.H24, now + timedelta(hours=23), now + timedelta(hours=25)),
        (ReminderSent.Kind.H2, now + timedelta(minutes=90), now + timedelta(minutes=150)),
    )

    sent = 0
    skipped = 0
    failed = 0

    for kind, start_from, start_to in windows:
        lessons = (
            Lesson.objects.filter(
                status=Lesson.Status.SCHEDULED,
                start__gte=start_from,
                start__lte=start_to,
            )
            .select_related("learner__user", "enquiry__contact", "instructor")
        )
        for lesson in lessons:
            if ReminderSent.objects.filter(lesson=lesson, kind=kind).exists():
                skipped += 1
                continue
            phones = _recipients_for_lesson(lesson, today)
            if not phones:
                skipped += 1
                continue

            body = _message_text(lesson, kind)
            any_ok = False
            all_ok = True
            for phone in phones:
                try:
                    sender.send(phone, body)
                    any_ok = True
                except Exception as exc:
                    all_ok = False
                    logger.warning("Reminder send failed for %s: %s", phone, exc)

            if any_ok and all_ok:
                ReminderSent.objects.create(lesson=lesson, kind=kind, sent_at=now)
                sent += 1
            elif any_ok:
                ReminderSent.objects.create(lesson=lesson, kind=kind, sent_at=now)
                sent += 1
                failed += 1
            else:
                failed += 1

    return {"sent": sent, "skipped": skipped, "failed": failed}
