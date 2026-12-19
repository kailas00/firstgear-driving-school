from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.billing.services import create_enrollment_invoice
from apps.core.audit import log_audit
from apps.core.permissions import HasRole
from apps.courses.models import Course

from .models import Enrollment, Learner

MAX_HOURS = 60


class EnrollSerializer(serializers.Serializer):
    course_id = serializers.UUIDField()
    # Only used for pay-by-the-hour courses (Refresher): how many hours they are buying.
    hours = serializers.IntegerField(required=False, min_value=1, max_value=MAX_HOURS)


class EnrollLearnerView(APIView):
    """POST /api/learners/<id>/enroll: put a learner on a course and bill the course fee."""

    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER)]

    def post(self, request, learner_id):
        learner = get_object_or_404(Learner.objects.select_related("user"), pk=learner_id)
        ser = EnrollSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        course = Course.objects.filter(pk=ser.validated_data["course_id"], is_active=True).first()
        if course is None:
            return Response({"detail": "That course was not found."}, status=status.HTTP_400_BAD_REQUEST)

        if course.pricing == Course.Pricing.PER_LESSON:
            hours = ser.validated_data.get("hours")
            if not hours:
                return Response(
                    {"detail": "How many hours is this learner buying?"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            price = course.price_paise * hours
        else:
            hours = course.lesson_count or 0
            price = course.price_paise
        if hours < 1:
            return Response({"detail": "This course has no lessons set up."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            Learner.objects.select_for_update().get(pk=learner.pk)
            if Enrollment.objects.filter(learner=learner, status=Enrollment.Status.ACTIVE).exists():
                return Response(
                    {"detail": "This learner is already on a course. Finish or cancel it first."},
                    status=status.HTTP_409_CONFLICT,
                )
            enrollment = Enrollment.objects.create(
                learner=learner,
                course=course,
                lessons_total=hours,
                start_date=timezone.localdate(),
                price_paise=price,
            )
            invoice = create_enrollment_invoice(enrollment, actor=request.user)
            log_audit(
                request.user,
                "ENROLL_LEARNER",
                "Enrollment",
                str(enrollment.id),
                request=request,
                metadata={"course": course.code, "hours": hours},
            )
            _close_enquiry(learner, course, request.user)

        return Response(
            {"enrollment_id": str(enrollment.id), "invoice_id": str(invoice.id), "hours": hours},
            status=status.HTTP_201_CREATED,
        )


def _close_enquiry(learner, course, actor):
    """Mark the learner's open enquiry as won, so it leaves the Inbox."""
    from apps.crm.models import Enquiry
    from apps.crm.pipeline import TransitionError, change_status

    phone = learner.user.phone
    if not phone:
        return
    for enq in Enquiry.objects.filter(contact__phone=phone, converted_learner__isnull=True).exclude(
        status__in=[Enquiry.Status.ENROLLED, Enquiry.Status.LOST]
    ):
        try:
            enq.converted_learner = learner
            enq.save(update_fields=["converted_learner", "updated_at"])
            change_status(enq, Enquiry.Status.ENROLLED, actor=actor)
        except TransitionError:
            # Not allowed from this stage (e.g. brand new): leave it for staff to close.
            enq.converted_learner = None
            enq.save(update_fields=["converted_learner", "updated_at"])
