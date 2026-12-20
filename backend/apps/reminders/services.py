import logging
from datetime import date, timedelta

from django.utils import timezone

from apps.learners.access import notifiable_parents
from apps.lessons.models import Lesson
from apps.notifications.senders import notify_contact, notify_users

from .models import ReminderSent

logger = logging.getLogger(__name__)


def _is_under_18(dob: date | None, today: date) -> bool:
    if dob is None:
        return False
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    return age < 18


def _recipients_for_lesson(lesson: Lesson, today: date) -> tuple[list, str]:
    """People to tell: accounts (always get an in-app notice, email if allowed) and,
    for a trial visitor with no account, a plain email address."""
    users: list = []
    contact_email = ""
    if lesson.learner is not None:
        users.append(lesson.learner.user)
        if _is_under_18(lesson.learner.date_of_birth, today):
            users.extend(notifiable_parents(lesson.learner))
    elif lesson.enquiry is not None:
        contact_email = (lesson.enquiry.contact.email or "").strip()
    return users, contact_email


def _message_text(lesson: Lesson, kind: str) -> str:
    local_start = timezone.localtime(lesson.start)
    time_str = local_start.strftime("%I:%M %p").lstrip("0")
    if kind == ReminderSent.Kind.H24:
        first_name = lesson.instructor.first_name or lesson.instructor.username
        return (
            f"FirstGear: Reminder, your lesson is tomorrow at {time_str} "
            f"with {first_name}. Open the app if you need to change it."
        )
    return (
        f"FirstGear: Your lesson starts at {time_str}. "
        "Please be ready at your pickup point."
    )


def send_due_reminders(now=None) -> dict:
    if now is None:
        now = timezone.now()
    today = timezone.localtime(now).date()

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
            users, contact_email = _recipients_for_lesson(lesson, today)
            if not users and not contact_email:
                skipped += 1
                continue

            body = _message_text(lesson, kind)
            subject = "Lesson reminder"
            try:
                if users:
                    notify_users(users, body, subject=subject)
                if contact_email:
                    notify_contact(contact_email, body, subject=subject)
            except Exception:
                logger.exception("Reminder failed for lesson %s", lesson.id)
                failed += 1
                continue
            ReminderSent.objects.create(lesson=lesson, kind=kind, sent_at=now)
            sent += 1

    return {"sent": sent, "skipped": skipped, "failed": failed}
