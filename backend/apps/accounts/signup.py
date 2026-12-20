"""Small account helpers: username generation, guardian placeholders, session cleanup."""

import re
import secrets

from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.utils import timezone

from .models import User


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
