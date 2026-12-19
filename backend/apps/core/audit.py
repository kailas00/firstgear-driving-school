import hmac

from django.conf import settings

from .models import AuditLog
from .net import client_ip

SENSITIVE_KEY_SUBSTRINGS = (
    "password",
    "code",
    "otp",
    "secret",
    "token",
    "aadhaar",
)


def sanitize_metadata(value):
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if any(sub in lowered for sub in SENSITIVE_KEY_SUBSTRINGS):
                continue
            cleaned[key] = sanitize_metadata(item)
        return cleaned
    if isinstance(value, list):
        return [sanitize_metadata(item) for item in value]
    return value


def _target_parts(target) -> tuple[str, str]:
    if target is None:
        return ("", "")
    if hasattr(target, "_meta") and hasattr(target, "pk"):
        return (target._meta.object_name, str(target.pk))
    if isinstance(target, tuple) and len(target) == 2:
        return (str(target[0]), str(target[1]))
    return (str(target), "")


def record(request_or_none, actor, action: str, target=None, **meta) -> AuditLog:
    target_type, target_id = _target_parts(target)
    ip_addr = client_ip(request_or_none) if request_or_none is not None else ""
    safe_meta = sanitize_metadata(meta)
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target_type[:64],
        target_id=target_id[:64],
        ip_address=ip_addr or None,
        metadata=safe_meta,
    )


def log_audit(
    actor,
    action: str,
    target_type: str,
    target_id: str = "",
    *,
    request=None,
    metadata: dict | None = None,
) -> AuditLog:
    """Thin wrapper around record() for callers passing (actor, action, target_type, target_id)."""
    return record(
        request,
        actor,
        action,
        target=(target_type, target_id),
        **(metadata or {}),
    )


def verify_cron_secret(request) -> bool:
    """Verify X-Cron-Secret header (or ?key= fallback for Vercel free cron) in constant time."""
    expected = getattr(settings, "CRON_SECRET", "") or ""
    if not expected:
        return False
    provided = request.headers.get("X-Cron-Secret") or request.query_params.get("key") or ""
    if not provided:
        return False
    return hmac.compare_digest(str(provided), str(expected))
