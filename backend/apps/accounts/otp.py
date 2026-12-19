import hashlib
import hmac
import secrets
import uuid
from datetime import timedelta

import phonenumbers
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.notifications.senders import get_sender

from .models import OtpChallenge

OTP_TTL = timedelta(minutes=5)
MAX_ATTEMPTS = 5
OTP_MESSAGE_TEMPLATE = (
    "Your FirstGear code is {code}. It expires in 5 minutes. Never share it."
)


def _hash_code(challenge_id, code: str) -> str:
    key = f"{settings.SECRET_KEY}{challenge_id}".encode("utf-8")
    return hmac.new(key, code.encode("utf-8"), hashlib.sha256).hexdigest()


def phone_hint(phone: str) -> str:
    raw = (phone or "").strip()
    digits = "".join(ch for ch in raw if ch.isdigit())
    last4 = digits[-4:] if len(digits) >= 4 else digits
    try:
        parsed = phonenumbers.parse(raw, "IN")
        country_code = f"+{parsed.country_code}"
    except phonenumbers.NumberParseException:
        country_code = "+91"
    return f"{country_code} {'\u2022' * 6}{last4}"


def issue_code(user, purpose: str) -> None:
    if not user.phone:
        raise ValueError("User has no phone number.")
    now = timezone.now()
    code = f"{secrets.randbelow(1_000_000):06d}"
    challenge_id = uuid.uuid4()

    with transaction.atomic():
        OtpChallenge.objects.filter(
            user=user,
            purpose=purpose,
            used_at__isnull=True,
        ).update(used_at=now, updated_at=now)
        OtpChallenge.objects.create(
            id=challenge_id,
            user=user,
            purpose=purpose,
            code_hash=_hash_code(challenge_id, code),
            expires_at=now + OTP_TTL,
        )
        body = OTP_MESSAGE_TEMPLATE.format(code=code)
        get_sender().send(user.phone, body)


def verify_code(user, purpose: str, code: str) -> bool:
    if not isinstance(code, str) or len(code) != 6 or not code.isdigit():
        return False
    now = timezone.now()
    with transaction.atomic():
        challenge = (
            OtpChallenge.objects.select_for_update()
            .filter(user=user, purpose=purpose, used_at__isnull=True)
            .order_by("-created_at")
            .first()
        )
        if challenge is None:
            return False
        if challenge.expires_at <= now or challenge.attempts >= MAX_ATTEMPTS:
            return False

        expected = _hash_code(challenge.id, code)
        if hmac.compare_digest(challenge.code_hash, expected):
            challenge.used_at = now
            challenge.save(update_fields=["used_at", "updated_at"])
            return True

        challenge.attempts += 1
        challenge.save(update_fields=["attempts", "updated_at"])
        return False


def issue_phone_code(phone: str, purpose: str, *, user=None) -> None:
    """Issue an OTP bound to a normalised phone number (reused by signup/reset)."""
    if not phone:
        raise ValueError("Phone number is required.")
    now = timezone.now()
    code = f"{secrets.randbelow(1_000_000):06d}"
    challenge_id = uuid.uuid4()

    with transaction.atomic():
        OtpChallenge.objects.filter(
            phone=phone,
            purpose=purpose,
            used_at__isnull=True,
        ).update(used_at=now, updated_at=now)
        OtpChallenge.objects.create(
            id=challenge_id,
            user=user,
            phone=phone,
            purpose=purpose,
            code_hash=_hash_code(challenge_id, code),
            expires_at=now + OTP_TTL,
        )
        body = OTP_MESSAGE_TEMPLATE.format(code=code)
        get_sender().send(phone, body)


def verify_phone_code(phone: str, purpose: str, code: str) -> bool:
    """Verify and consume an OTP bound to a normalised phone number."""
    if not isinstance(code, str) or len(code) != 6 or not code.isdigit():
        return False
    now = timezone.now()
    with transaction.atomic():
        challenge = (
            OtpChallenge.objects.select_for_update()
            .filter(phone=phone, purpose=purpose, used_at__isnull=True)
            .order_by("-created_at")
            .first()
        )
        if challenge is None:
            return False
        if challenge.expires_at <= now or challenge.attempts >= MAX_ATTEMPTS:
            return False

        expected = _hash_code(challenge.id, code)
        if hmac.compare_digest(challenge.code_hash, expected):
            challenge.used_at = now
            challenge.save(update_fields=["used_at", "updated_at"])
            return True

        challenge.attempts += 1
        challenge.save(update_fields=["attempts", "updated_at"])
        return False
