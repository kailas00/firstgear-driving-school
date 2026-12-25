"""One place that tells people things: an in-app notice for everyone, plus an
email when the person has a confirmed address and wants reminders.

Nothing here raises. A broken mail server must never stop a booking, a payment
or a cancellation, so every failure is logged and swallowed."""

import logging

from django.conf import settings
from django.core.mail import send_mail

from .models import NotificationLog, Notice

logger = logging.getLogger(__name__)

FOOTER_USER = (
    "\n\n--\nYou get this because email reminders are on for your FirstGear account. "
    "You can turn them off on your account page."
)
FOOTER_CONTACT = "\n\n--\nYou get this because you gave this address to FirstGear driving school."


def _plain(body: str) -> str:
    """The message without its prefix, under the school's own name."""
    return body.removeprefix("FirstGear: ").replace("FirstGear", settings.SCHOOL_NAME)


def _subject(body: str, subject: str | None) -> str:
    if subject:
        return subject
    first = _plain(body).strip().splitlines()[0] if body.strip() else "Update"
    return f"{settings.SCHOOL_NAME}: " + (first[:70] + "…" if len(first) > 70 else first)


def send_email(email: str, body: str, *, subject: str | None = None, footer: str = FOOTER_CONTACT) -> bool:
    """Send one email and record the result. Returns True when the mail server accepted it."""
    email = (email or "").strip()
    if not email:
        return False
    text = _plain(body)
    log = NotificationLog(to=email, body=body, channel=NotificationLog.Channel.EMAIL)
    try:
        send_mail(
            _subject(body, subject),
            text + footer.replace("FirstGear", settings.SCHOOL_NAME),
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=False,
        )
        log.status = NotificationLog.Status.SENT
        ok = True
    except Exception as exc:  # network, auth, bad address: never break the caller
        logger.warning("Failed to email %s: %s", email, exc)
        log.status = NotificationLog.Status.FAILED
        log.error = str(exc)[:500]
        ok = False
    try:
        log.save()
    except Exception:
        logger.exception("Could not save notification log")
    return ok


def can_email(user) -> bool:
    return bool(
        user is not None
        and user.is_active
        and user.email
        and user.email_verified
        and user.email_reminders
    )


def notify_user(user, body: str, *, subject: str | None = None) -> bool:
    """Tell a person. Always puts a notice in their FirstGear inbox; also emails when allowed.
    Returns True when an email was sent."""
    if user is None:
        return False
    try:
        Notice.objects.create(user=user, body=_plain(body))
    except Exception:
        logger.exception("Could not save in-app notice")
    if not can_email(user):
        return False
    return send_email(user.email, body, subject=subject, footer=FOOTER_USER)


def notify_users(users, body: str, *, subject: str | None = None) -> int:
    """Tell several people once each (duplicates by id are skipped). Returns emails sent."""
    seen, sent = set(), 0
    for user in users:
        if user is None or user.pk in seen:
            continue
        seen.add(user.pk)
        sent += 1 if notify_user(user, body, subject=subject) else 0
    return sent


def notify_contact(email: str, body: str, *, subject: str | None = None) -> bool:
    """Email someone who has no account yet (an enquiry or a trial visitor).
    Used only for a message they asked for by filling in the form."""
    return send_email(email, body, subject=subject, footer=FOOTER_CONTACT)
