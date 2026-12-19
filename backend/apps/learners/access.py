from apps.accounts.models import User

from .models import Learner, ParentLink

VALID_SCOPES = ("progress", "payments", "whatsapp", "tracking")


def parent_can(parent_user, learner: Learner, scope: str) -> bool:
    """Return True if parent_user has an active, non-revoked link granting scope.

    Revoked links always return False. Parents are view-only.
    """
    if parent_user is None or learner is None or scope not in VALID_SCOPES:
        return False
    if getattr(parent_user, "role", None) != User.Role.PARENT:
        return False

    link = ParentLink.objects.filter(
        parent=parent_user,
        learner=learner,
        revoked_at__isnull=True,
    ).first()
    if link is None:
        return False
    if scope in ("progress", "tracking"):
        return bool(link.can_view_progress)
    if scope == "payments":
        return bool(link.can_view_payments)
    if scope == "whatsapp":
        return bool(link.can_receive_whatsapp)
    return False


def notifiable_parents(learner: Learner) -> list[User]:
    """Return active parent Users who have consented to receive WhatsApp updates."""
    if learner is None:
        return []
    links = (
        ParentLink.objects.select_related("parent")
        .filter(
            learner=learner,
            revoked_at__isnull=True,
            can_receive_whatsapp=True,
            parent__is_active=True,
        )
    )
    return [link.parent for link in links]
