import json

import phonenumbers

from django.core.cache import cache
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.billing.models import Invoice, Payment
from apps.core.audit import record
from apps.core.permissions import HasRole, IsStaffOrOwner
from apps.crm.models import Enquiry
from apps.crm.phone import InvalidPhone, normalize_phone
from apps.learners.access import parent_can
from apps.learners.models import Enrollment, Learner, ParentLink
from apps.lessons.models import Lesson
from apps.licensing.models import LicenceRecord
from apps.vault.models import Document

EXPORT_LIMIT_PER_HOUR = 3


def phone_hint(phone: str) -> str:
    """Masked number for people who may not see the real one, e.g. +91 ••••••1234."""
    raw = (phone or "").strip()
    digits = "".join(ch for ch in raw if ch.isdigit())
    last4 = digits[-4:] if len(digits) >= 4 else digits
    try:
        country_code = f"+{phonenumbers.parse(raw, 'IN').country_code}"
    except phonenumbers.NumberParseException:
        country_code = "+91"
    return f"{country_code} {chr(0x2022) * 6}{last4}"


def _build_overview(
    learner: Learner,
    *,
    include_staff_notes: bool,
    instructor_only: bool,
    include_payments: bool = True,
) -> dict:
    full_name = learner.user.get_full_name() or learner.user.username
    profile = {
        "id": str(learner.id),
        "username": learner.user.username,
        "full_name": full_name,
        "phone_masked": phone_hint(learner.user.phone) if learner.user.phone else "",
        # Staff call learners and fill RTO forms, so they see the real number.
        "phone": (learner.user.phone or "") if include_staff_notes else "",
        # Email details are for staff and the owner only.
        **(
            {
                "email": learner.user.email or "",
                "email_reminders": learner.user.email_reminders,
                "email_verified": learner.user.email_verified,
            }
            if include_staff_notes
            else {}
        ),
        "date_of_birth": learner.date_of_birth.isoformat() if learner.date_of_birth else None,
        "pickup_address": learner.pickup_address,
        "prefers_female_instructor": learner.prefers_female_instructor,
    }

    lessons_qs = (
        Lesson.objects.filter(learner=learner)
        .select_related("instructor", "vehicle")
        .order_by("-start")[:10]
    )
    lessons = [
        {
            "id": str(l.id),
            "start": l.start.isoformat(),
            "end": l.end.isoformat(),
            "kind": l.kind,
            "status": l.status,
            "instructor_name": l.instructor.get_full_name() or l.instructor.username,
            "vehicle_name": l.vehicle.name,
        }
        for l in lessons_qs
    ]

    if instructor_only:
        return {"profile": profile, "lessons": lessons}

    parents = [
        {
            "id": str(link.parent_id),
            "name": link.parent.get_full_name() or link.parent.username,
            "phone": link.parent.phone if include_staff_notes and link.parent.phone else "",
            "phone_masked": phone_hint(link.parent.phone) if link.parent.phone else "",
            **(
                {
                    "email": link.parent.email or "",
                    "email_reminders": link.parent.email_reminders,
                    "email_verified": link.parent.email_verified,
                }
                if include_staff_notes
                else {}
            ),
        }
        for link in ParentLink.objects.filter(learner=learner).select_related("parent")
    ]

    enrollments = [
        {
            "id": str(e.id),
            "course_name": e.course.name,
            "status": e.status,
            "lessons_used": e.lessons_used,
            "lessons_total": e.lessons_total,
            "start_date": e.start_date.isoformat(),
        }
        for e in Enrollment.objects.filter(learner=learner).select_related("course")
    ]

    lic = LicenceRecord.objects.filter(learner=learner).first()
    licence = (
        {
            "stage": lic.stage,
            "ll_number": lic.ll_number,
            "ll_issued_on": lic.ll_issued_on.isoformat() if lic.ll_issued_on else None,
            "ll_expires_on": lic.ll_expires_on.isoformat() if lic.ll_expires_on else None,
            "dl_test_date": lic.dl_test_date.isoformat() if lic.dl_test_date else None,
        }
        if lic is not None
        else None
    )

    documents = [
        {
            "id": str(d.id),
            "doc_type": d.doc_type,
            "original_filename": d.original_filename,
            "aadhaar_masked": d.masked_aadhaar,
            "erased_at": d.erased_at.isoformat() if d.erased_at else None,
            "created_at": d.created_at.isoformat(),
        }
        for d in Document.objects.filter(learner=learner).only(
            "id", "doc_type", "original_filename", "aadhaar_last4", "erased_at", "created_at"
        )
    ]

    invoices = [
        {
            "id": str(inv.id),
            "number": inv.number,
            "status": inv.status,
            "total_paise": inv.total_paise,
            "created_at": inv.created_at.isoformat(),
        }
        for inv in Invoice.objects.filter(learner=learner)
    ] if include_payments else []

    history: list[dict] = []
    if include_staff_notes:
        enquiries = (
            Enquiry.objects.filter(converted_learner=learner)
            .prefetch_related("activities")
        )
        for enq in enquiries:
            history.append(
                {
                    "enquiry_id": str(enq.id),
                    "source": enq.source,
                    "status": enq.status,
                    "notes": enq.notes,
                    "activities": [
                        {
                            "kind": act.kind,
                            "summary": act.summary,
                            "created_at": act.created_at.isoformat(),
                        }
                        for act in enq.activities.all()
                    ],
                }
            )

    return {
        "profile": profile,
        "parents": parents,
        "enrollments": enrollments,
        "lessons": lessons,
        "licence": licence,
        "documents": documents,
        "invoices": invoices,
        "history": history,
    }


class LearnerOverviewView(APIView):
    permission_classes = [
        HasRole(
            User.Role.OWNER,
            User.Role.STAFF,
            User.Role.LEARNER,
            User.Role.PARENT,
            User.Role.INSTRUCTOR,
        )
    ]

    def get(self, request, learner_id):
        learner = get_object_or_404(Learner.objects.select_related("user"), pk=learner_id)
        user = request.user
        include_staff_notes = False
        instructor_only = False
        include_payments = True

        if user.role in (User.Role.OWNER, User.Role.STAFF):
            include_staff_notes = True
        elif user.role == User.Role.LEARNER:
            if learner.user_id != user.id:
                return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        elif user.role == User.Role.PARENT:
            if not parent_can(user, learner, "progress"):
                return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
            include_payments = parent_can(user, learner, "payments")
        elif user.role == User.Role.INSTRUCTOR:
            if not Lesson.objects.filter(instructor=user, learner=learner).exists():
                return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
            instructor_only = True

        return Response(
            _build_overview(
                learner,
                include_staff_notes=include_staff_notes,
                instructor_only=instructor_only,
                include_payments=include_payments,
            )
        )


class LearnerSearchView(APIView):
    permission_classes = [IsStaffOrOwner]

    def get(self, request):
        q = (request.query_params.get("q") or "").strip()
        qs = Learner.objects.select_related("user").all()
        if q:
            filters = (
                Q(user__first_name__icontains=q)
                | Q(user__last_name__icontains=q)
                | Q(user__username__icontains=q)
                | Q(user__phone__icontains=q)
            )
            digits = "".join(ch for ch in q if ch.isdigit())
            if len(digits) >= 8:
                try:
                    normalized = normalize_phone(q)
                    filters |= Q(user__phone=normalized)
                except InvalidPhone:
                    pass
            qs = qs.filter(filters)

        results = [
            {
                "id": str(l.id),
                "username": l.user.username,
                "full_name": l.user.get_full_name() or l.user.username,
                "phone": l.user.phone,
                "date_of_birth": l.date_of_birth.isoformat() if l.date_of_birth else None,
                "pickup_address": l.pickup_address,
                "prefers_female_instructor": l.prefers_female_instructor,
            }
            for l in qs[:20]
        ]
        return Response(results)


class LearnerDataExportView(APIView):
    permission_classes = [HasRole(User.Role.OWNER, User.Role.LEARNER, User.Role.PARENT)]

    def get(self, request, learner_id):
        learner = get_object_or_404(Learner.objects.select_related("user"), pk=learner_id)
        user = request.user
        if user.role == User.Role.LEARNER and learner.user_id != user.id:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        if user.role == User.Role.PARENT and not parent_can(user, learner, "progress"):
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)

        can_see_payments = user.role != User.Role.PARENT or parent_can(user, learner, "payments")
        hour_bucket = timezone.now().strftime("%Y%m%d%H")
        rl_key = f"dpdp_export:{user.id}:{hour_bucket}"
        count = int(cache.get(rl_key, 0))
        if count >= EXPORT_LIMIT_PER_HOUR:
            return Response(
                {"detail": "Export limit reached (3 per hour). Please try again later."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        cache.set(rl_key, count + 1, timeout=3600)

        overview = _build_overview(
            learner,
            include_staff_notes=(user.role == User.Role.OWNER),
            instructor_only=False,
            include_payments=can_see_payments,
        )
        all_lessons = [
            {
                "id": str(l.id),
                "start": l.start.isoformat(),
                "end": l.end.isoformat(),
                "kind": l.kind,
                "status": l.status,
            }
            for l in Lesson.objects.filter(learner=learner).order_by("start")
        ]
        payments = [
            {
                "id": str(p.id),
                "invoice_id": str(p.invoice_id),
                "amount_paise": p.amount_paise,
                "method": p.method,
                "reference": p.reference,
                "received_at": p.received_at.isoformat(),
            }
            for p in Payment.objects.filter(invoice__learner=learner).order_by("received_at")
        ] if can_see_payments else []

        export_payload = {
            **overview,
            "all_lessons": all_lessons,
            "payments": payments,
            "exported_at": timezone.now().isoformat(),
        }

        record(request, user, "DATA_EXPORT", learner)

        response = HttpResponse(
            json.dumps(export_payload, indent=2),
            content_type="application/json",
        )
        response["Content-Disposition"] = (
            f'attachment; filename="learner-{learner.user.username}-data.json"'
        )
        return response
