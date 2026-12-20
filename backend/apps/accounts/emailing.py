"""Email confirmation and password-reset links for a person's own address."""

from django.conf import settings
from django.core import signing
from django.core.cache import cache

from apps.notifications.senders import send_email

VERIFY_SALT = "email-verify"
RESET_SALT = "password-reset"
VERIFY_MAX_AGE = 3 * 24 * 3600
RESET_MAX_AGE = 3600
RESEND_LIMIT = 3
RESEND_WINDOW = 3600

VERIFY_FOOTER = "\n\n--\nIf you did not ask for this, you can ignore this email."


def _link(path: str, token: str) -> str:
    return f"{(settings.FRONTEND_URL or '').rstrip('/')}{path}?token={token}"


def make_verify_token(user) -> str:
    return signing.TimestampSigner(salt=VERIFY_SALT).sign_object(
        {"uid": str(user.id), "email": user.email}
    )


def read_verify_token(token: str, max_age: int = VERIFY_MAX_AGE) -> dict:
    """Raises signing.BadSignature (incl. SignatureExpired) when the token is no good."""
    data = signing.TimestampSigner(salt=VERIFY_SALT).unsign_object(token, max_age=max_age)
    if not isinstance(data, dict):
        raise signing.BadSignature("bad payload")
    return data


def send_verification_email(user) -> bool:
    if not user.email:
        return False
    link = _link("/verify-email", make_verify_token(user))
    body = (
        f"Hello {user.first_name or user.username},\n\n"
        "Please confirm this email address so FirstGear can send you lesson reminders:\n\n"
        f"{link}\n\nThe link works for 3 days."
    )
    return send_email(
        user.email, body, subject="Confirm your email for FirstGear", footer=VERIFY_FOOTER
    )


def resend_allowed(user) -> bool:
    """Count one attempt; False once the person has used up their hourly allowance."""
    key = f"email_resend:{user.id}"
    cache.add(key, 0, timeout=RESEND_WINDOW)
    try:
        used = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=RESEND_WINDOW)
        used = 1
    return used <= RESEND_LIMIT


def make_reset_token(user) -> str:
    # The password hash is part of the payload, so a link stops working once used.
    return signing.TimestampSigner(salt=RESET_SALT).sign_object(
        {"uid": str(user.id), "pw": user.password[-12:]}
    )


def read_reset_token(token: str, max_age: int = RESET_MAX_AGE) -> dict:
    data = signing.TimestampSigner(salt=RESET_SALT).unsign_object(token, max_age=max_age)
    if not isinstance(data, dict):
        raise signing.BadSignature("bad payload")
    return data


def send_reset_email(user) -> bool:
    link = _link("/reset-password", make_reset_token(user))
    body = (
        f"Hello {user.first_name or user.username},\n\n"
        f"Use this link to choose a new FirstGear password:\n\n{link}\n\nThe link works for 1 hour."
    )
    return send_email(
        user.email, body, subject="Reset your FirstGear password", footer=VERIFY_FOOTER
    )
