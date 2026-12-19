import re
import secrets

from django.db import transaction

from apps.accounts.models import User
from apps.learners.models import Learner, ParentLink
from apps.lessons.models import Lesson

from .models import Enquiry
from .pipeline import change_status

CONVERTIBLE_STATUSES = (
    Enquiry.Status.CONTACTED,
    Enquiry.Status.TRIAL_BOOKED,
    Enquiry.Status.TRIAL_DONE,
)


class ConversionError(ValueError):
    """Raised when an enquiry cannot be converted into a Learner."""


def _split_name(full_name: str) -> tuple[str, str]:
    cleaned = (full_name or "").strip()
    if not cleaned:
        return ("", "")
    parts = cleaned.split(None, 1)
    if len(parts) == 1:
        return (parts[0], "")
    return (parts[0], parts[1])


def _generate_username(full_name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "", (full_name or "").lower())[:16] or "learner"
    while True:
        candidate = f"{slug}_{secrets.token_hex(2)}"
        if not User.objects.filter(username=candidate).exists():
            return candidate


def _create_user(*, full_name: str, role: str, phone: str | None, email: str = "") -> User:
    first_name, last_name = _split_name(full_name)
    user = User(
        username=_generate_username(full_name),
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        role=role,
    )
    user.set_unusable_password()
    user.save()
    return user


def convert(enquiry: Enquiry, *, actor=None) -> Learner:
    with transaction.atomic():
        locked = Enquiry.objects.select_for_update().get(pk=enquiry.pk)
        if locked.converted_learner_id is not None:
            raise ConversionError("This enquiry has already been converted to a learner.")
        if locked.status not in CONVERTIBLE_STATUSES:
            raise ConversionError(
                "Enquiry must be CONTACTED, TRIAL_BOOKED, or TRIAL_DONE to convert."
            )
        enquiry.refresh_from_db()
        contact = enquiry.contact
        prefers_female = Enquiry.Tag.FEMALE_INSTRUCTOR in (enquiry.tags or [])
        existing = User.objects.select_for_update().filter(phone=contact.phone).first()

        if enquiry.for_whom == Enquiry.ForWhom.SELF:
            if existing is not None:
                if existing.role != User.Role.LEARNER:
                    raise ConversionError(
                        "An account with this phone already exists with a different role."
                    )
                learner_user = existing
            else:
                learner_user = _create_user(
                    full_name=contact.name,
                    role=User.Role.LEARNER,
                    phone=contact.phone,
                    email=contact.email,
                )

            learner, created = Learner.objects.get_or_create(
                user=learner_user,
                defaults={
                    "date_of_birth": enquiry.learner_date_of_birth,
                    "pickup_address": enquiry.pickup_address,
                    "prefers_female_instructor": prefers_female,
                },
            )
            if not created:
                updated_fields = []
                if enquiry.pickup_address and not learner.pickup_address:
                    learner.pickup_address = enquiry.pickup_address
                    updated_fields.append("pickup_address")
                if prefers_female and not learner.prefers_female_instructor:
                    learner.prefers_female_instructor = True
                    updated_fields.append("prefers_female_instructor")
                if enquiry.learner_date_of_birth and not learner.date_of_birth:
                    learner.date_of_birth = enquiry.learner_date_of_birth
                    updated_fields.append("date_of_birth")
                if updated_fields:
                    learner.save(update_fields=[*updated_fields, "updated_at"])
        else:
            if existing is not None:
                if existing.role != User.Role.PARENT:
                    raise ConversionError(
                        "An account with this phone already exists with a different role."
                    )
                parent_user = existing
            else:
                parent_user = _create_user(
                    full_name=contact.name,
                    role=User.Role.PARENT,
                    phone=contact.phone,
                    email=contact.email,
                )

            child_name = enquiry.learner_name or f"{contact.name} Child"
            learner_user = _create_user(
                full_name=child_name,
                role=User.Role.LEARNER,
                phone=None,
                email="",
            )
            learner = Learner.objects.create(
                user=learner_user,
                date_of_birth=enquiry.learner_date_of_birth,
                pickup_address=enquiry.pickup_address,
                prefers_female_instructor=prefers_female,
            )
            ParentLink.objects.get_or_create(parent=parent_user, learner=learner)

        Lesson.objects.filter(enquiry=enquiry).update(enquiry=None, learner=learner)

        enquiry.converted_learner = learner
        enquiry.save(update_fields=["converted_learner", "updated_at"])
        change_status(enquiry, Enquiry.Status.ENROLLED, actor=actor)
        return learner
