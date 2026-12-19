import re
import secrets

from django.contrib.auth.password_validation import validate_password
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone

from apps.learners.models import Learner

from .models import OtpChallenge, User
from .otp import issue_phone_code, verify_phone_code

PENDING_SIGNUP_TTL_SECONDS = 600


def _pending_signup_key(phone: str) -> str:
    return f"pending_signup:{phone}"


def _generate_username(full_name: str, phone: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", (full_name or "").strip().lower()).strip("_")
    base = slug[:20] or f"learner_{phone[-4:]}"
    candidate = base
    while User.objects.filter(username=candidate).exists():
        candidate = f"{base[:18]}_{secrets.token_hex(2)}"
    return candidate


def _split_name(full_name: str) -> tuple[str, str]:
    parts = [p for p in (full_name or "").strip().split() if p]
    if not parts:
        return "", ""
    return parts[0][:150], " ".join(parts[1:])[:150]


def _clear_lockout_counters(user: User) -> None:
    try:
        from apps.privacy.backends import fail_key_for_username, lock_key_for_username

        cache.delete(fail_key_for_username(user.username))
        cache.delete(lock_key_for_username(user.username))
    except ImportError:
        return


def _note_crm_signup(phone: str, actor: User) -> None:
    try:
        from apps.crm.models import Activity, Enquiry

        enquiry = (
            Enquiry.objects.select_related("contact")
            .filter(contact__phone=phone)
            .order_by("-created_at")
            .first()
        )
        if enquiry is not None:
            Activity.objects.create(
                enquiry=enquiry,
                kind=Activity.Kind.NOTE,
                summary="Signed up online",
                created_by=actor,
            )
    except ImportError:
        return


def _is_placeholder_parent(phone: str) -> bool:
    """A guardian account created by a learner's invite that nobody has used yet."""
    return User.objects.filter(
        phone=phone,
        role=User.Role.PARENT,
        last_login__isnull=True,
        password__startswith="!",
    ).exists()


def _phone_taken(phone: str) -> bool:
    return User.objects.filter(phone=phone).exists() and not _is_placeholder_parent(phone)


def start_signup(*, full_name: str, phone: str, email: str = "") -> None:
    """Start phone-OTP signup. Silently no-ops if phone already exists."""
    if _phone_taken(phone):
        return
    cache.set(
        _pending_signup_key(phone),
        {"full_name": full_name.strip(), "email": (email or "").strip()},
        timeout=PENDING_SIGNUP_TTL_SECONDS,
    )
    issue_phone_code(phone, OtpChallenge.Purpose.SIGNUP)


def complete_signup(*, phone: str, code: str, password: str) -> User:
    """Verify signup OTP and always create a LEARNER user + minimal Learner profile."""
    if _phone_taken(phone):
        raise ValueError("Invalid or expired code.")
    if not verify_phone_code(phone, OtpChallenge.Purpose.SIGNUP, code):
        raise ValueError("Invalid or expired code.")

    pending = cache.get(_pending_signup_key(phone)) or {}
    full_name = str(pending.get("full_name") or "").strip()
    email = str(pending.get("email") or "").strip()
    first_name, last_name = _split_name(full_name)
    username = _generate_username(full_name, phone)

    probe_user = User(username=username, first_name=first_name, last_name=last_name, email=email)
    try:
        validate_password(password, user=probe_user)
    except DjangoValidationError as exc:
        raise ValueError(" ".join(exc.messages)) from exc

    with transaction.atomic():
        # The code proves this person owns the number, so a never-used guardian
        # placeholder invited by someone else gives way to their real account.
        if _is_placeholder_parent(phone):
            User.objects.filter(phone=phone, role=User.Role.PARENT).delete()
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=User.Role.LEARNER,
        )
        Learner.objects.create(user=user, profile_complete=False)
        _note_crm_signup(phone, user)

    cache.delete(_pending_signup_key(phone))
    return user


def start_password_reset(*, phone: str) -> None:
    """Send password reset OTP only if an active account exists for phone."""
    user = User.objects.filter(phone=phone, is_active=True).first()
    if user is None:
        return
    issue_phone_code(phone, OtpChallenge.Purpose.PASSWORD_RESET, user=user)


def invalidate_other_sessions(user: User, *, keep_session_key: str | None = None) -> int:
    now = timezone.now()
    removed = 0
    for session in Session.objects.filter(expire_date__gte=now).iterator():
        if keep_session_key and session.session_key == keep_session_key:
            continue
        data = session.get_decoded()
        if str(data.get("_auth_user_id")) == str(user.id):
            session.delete()
            removed += 1
    return removed


def confirm_password_reset(
    *,
    phone: str,
    code: str,
    new_password: str,
    keep_session_key: str | None = None,
) -> User:
    user = User.objects.filter(phone=phone, is_active=True).first()
    if user is None or not verify_phone_code(phone, OtpChallenge.Purpose.PASSWORD_RESET, code):
        raise ValueError("Invalid or expired code.")

    try:
        validate_password(new_password, user=user)
    except DjangoValidationError as exc:
        raise ValueError(" ".join(exc.messages)) from exc

    user.set_password(new_password)
    user.save(update_fields=["password"])
    _clear_lockout_counters(user)
    invalidate_other_sessions(user, keep_session_key=keep_session_key)
    return user
