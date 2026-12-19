from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.core.cache import cache
from django.dispatch import receiver

from apps.core.audit import record
from apps.core.net import client_ip

from .backends import (
    LOCKOUT_THRESHOLD,
    LOCKOUT_WINDOW_SECONDS,
    fail_key_for_ip,
    fail_key_for_username,
    lock_key_for_username,
)


@receiver(user_login_failed)
def on_login_failed(sender, credentials, request, **kwargs):
    username = str((credentials or {}).get("username") or "").strip().lower()
    ip = client_ip(request) if request is not None else ""

    if ip:
        ip_key = fail_key_for_ip(ip)
        ip_count = int(cache.get(ip_key, 0)) + 1
        cache.set(ip_key, ip_count, timeout=LOCKOUT_WINDOW_SECONDS)

    if not username:
        return

    user_key = fail_key_for_username(username)
    count = int(cache.get(user_key, 0)) + 1
    cache.set(user_key, count, timeout=LOCKOUT_WINDOW_SECONDS)

    lock_key = lock_key_for_username(username)
    if count >= LOCKOUT_THRESHOLD and not cache.get(lock_key):
        cache.set(lock_key, True, timeout=LOCKOUT_WINDOW_SECONDS)
        record(request, None, "LOGIN_LOCKED", ("User", username), attempts=count)


@receiver(user_logged_in)
def on_login_succeeded(sender, request, user, **kwargs):
    username = (user.username or "").strip().lower()
    if username:
        cache.delete(fail_key_for_username(username))
        cache.delete(lock_key_for_username(username))
