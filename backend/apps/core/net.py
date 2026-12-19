from django.conf import settings


def client_ip(request) -> str:
    """Best-effort client IP; honours X-Forwarded-For only when explicitly trusted."""
    if getattr(settings, "CRM_TRUST_X_FORWARDED_FOR", False):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            first = forwarded.split(",")[0].strip()
            if first:
                return first
    return request.META.get("REMOTE_ADDR", "") or ""
