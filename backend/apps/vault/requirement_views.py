from django.shortcuts import get_object_or_404
from rest_framework import serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.audit import log_audit
from apps.core.models import AuditLog
from apps.core.permissions import HasRole, IsOwner
from apps.courses.models import Course
from apps.learners.access import parent_can
from apps.learners.models import Enrollment, Learner

from .models import Document, DocumentRequirement
from .requirements import (
    applicable_requirements,
    can_transition,
    checklist_for_enrollment,
)


class DocumentRequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRequirement
        fields = [
            "id",
            "course",
            "doc_type",
            "label",
            "required",
            "applies_to",
            "sort_order",
        ]


class DocumentRequirementConfigViewSet(viewsets.ModelViewSet):
    queryset = DocumentRequirement.objects.select_related("course").all()
    serializer_class = DocumentRequirementSerializer
    permission_classes = [IsOwner]


class ApplicableRequirementsView(APIView):
    permission_classes = [
        HasRole(User.Role.LEARNER, User.Role.STAFF, User.Role.OWNER, User.Role.PARENT)
    ]

    def get(self, request):
        course_id = request.query_params.get("course")
        if not course_id:
            return Response(
                {"detail": "course query parameter is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        course = get_object_or_404(Course, pk=course_id)
        learner = None
        if request.user.role == User.Role.LEARNER:
            learner = Learner.objects.filter(user=request.user).first()
        elif request.user.role in (User.Role.STAFF, User.Role.OWNER):
            learner_id = request.query_params.get("learner")
            if learner_id:
                learner = get_object_or_404(Learner, pk=learner_id)
        elif request.user.role == User.Role.PARENT:
            learner_id = request.query_params.get("learner")
            if learner_id:
                learner = get_object_or_404(Learner, pk=learner_id)
                if not parent_can(request.user, learner, "progress"):
                    return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)

        reqs = applicable_requirements(course, learner)
        return Response(DocumentRequirementSerializer(reqs, many=True).data)


class EnrollmentChecklistView(APIView):
    permission_classes = [
        HasRole(User.Role.LEARNER, User.Role.PARENT, User.Role.STAFF, User.Role.OWNER)
    ]

    def get(self, request, enrollment_id):
        enrollment = get_object_or_404(
            Enrollment.objects.select_related("course", "learner__user"),
            pk=enrollment_id,
        )
        user = request.user
        if user.role == User.Role.LEARNER and enrollment.learner.user_id != user.id:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        if user.role == User.Role.PARENT and not parent_can(user, enrollment.learner, "progress"):
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        return Response(checklist_for_enrollment(enrollment))


class MissingDocumentsView(APIView):
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER)]

    def get(self, request):
        enrollments = Enrollment.objects.select_related("course", "learner__user").filter(
            status=Enrollment.Status.ACTIVE
        )
        rows = []
        for enrollment in enrollments:
            summary = checklist_for_enrollment(enrollment)
            if summary["missing"]:
                rows.append(
                    {
                        "learner_id": str(enrollment.learner_id),
                        "learner_name": (
                            enrollment.learner.user.get_full_name()
                            or enrollment.learner.user.username
                        ),
                        "enrollment_id": str(enrollment.id),
                        "course_name": enrollment.course.name,
                        "missing": summary["missing"],
                    }
                )
        return Response(rows)


class DocumentStatusUpdateView(APIView):
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER)]

    def post(self, request, document_id):
        doc = get_object_or_404(Document, pk=document_id)
        new_status = str(request.data.get("status") or "").upper()
        note = str(request.data.get("note") or "").strip()

        if new_status not in Document.Status.values:
            return Response({"detail": "Invalid status."}, status=status.HTTP_400_BAD_REQUEST)
        if doc.erased_at is not None:
            return Response(
                {"detail": "This document was erased, so it can't be checked."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if new_status == Document.Status.VERIFIED and not AuditLog.objects.filter(
            actor=request.user, action="VAULT_DOWNLOAD", target_type="Document", target_id=str(doc.id)
        ).exists():
            return Response(
                {"detail": "Open the document and look at it before marking it as checked."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not can_transition(doc.status, new_status, request.user.role):
            return Response(
                {"detail": f"Cannot transition from {doc.status} to {new_status}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        last4 = str(request.data.get("aadhaar_last4") or "").strip()
        if new_status == Document.Status.VERIFIED and doc.doc_type == "AADHAAR" and not doc.aadhaar_last4:
            if not (len(last4) == 4 and last4.isdigit()):
                return Response(
                    {"detail": "Type the last 4 digits printed on the Aadhaar card."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            doc.aadhaar_last4 = last4
        if new_status in (Document.Status.REJECTED, Document.Status.REPLACEMENT_REQUIRED) and not note:
            return Response(
                {"detail": "A reason/note is required for rejection or replacement request."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        old_status = doc.status
        doc.status = new_status
        doc.review_note = note
        doc.save(update_fields=["status", "review_note", "aadhaar_last4", "updated_at"])
        log_audit(
            request.user,
            "VAULT_STATUS_CHANGE",
            "Document",
            str(doc.id),
            request=request,
            metadata={"old_status": old_status, "new_status": new_status},
        )
        return Response(
            {
                "id": str(doc.id),
                "status": doc.status,
                "review_note": doc.review_note,
                "masked_aadhaar": doc.masked_aadhaar,
            }
        )
