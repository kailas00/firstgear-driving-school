"""The office home screen: what needs doing now, and today's lessons."""

from datetime import timedelta

from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import AuditLog
from apps.core.permissions import IsStaffOrOwner
from apps.crm.models import Enquiry, TrialRequest
from apps.fleet.models import Breakdown
from apps.fleet.services import fleet_alerts
from apps.lessons.models import Lesson
from apps.lessons.reschedule import needs_new_time
from apps.recovery.models import Unavailability
from apps.vault.models import Document


class OfficeHomeView(APIView):
    permission_classes = [IsStaffOrOwner]

    def get(self, request):
        now, today = timezone.now(), timezone.localdate()
        # Most urgent first. The screen shows only the ones that aren't zero.
        todo = {
            "needs_new_time": needs_new_time().count(),
            "breakdowns": Breakdown.objects.exclude(status=Breakdown.Status.RESOLVED).count(),
            "time_off": Unavailability.objects.filter(
                resource_type=Unavailability.ResourceType.INSTRUCTOR,
                active=False, decided_at__isnull=True, end__gt=now,
            ).count(),
            "enquiries": Enquiry.objects.filter(
                first_contacted_at__isnull=True, status__in=Enquiry.OPEN_STATUSES
            ).count(),
            "trials": TrialRequest.objects.filter(status=TrialRequest.Status.REQUESTED).count(),
            "documents": Document.objects.filter(
                status__in=(Document.Status.SUBMITTED, Document.Status.UNDER_REVIEW)
            ).count(),
            "car_alerts": len(fleet_alerts()),
        }
        if request.user.role == "OWNER":
            todo["refunds"] = AuditLog.objects.filter(
                action="PAYMENT_NEEDS_REFUND", created_at__gte=now - timedelta(days=7)
            ).count()
        lessons = (
            Lesson.objects.select_related("learner__user", "enquiry__contact", "instructor", "vehicle")
            .filter(start__date=today)
            .exclude(status=Lesson.Status.CANCELLED)
            .order_by("start")
        )
        return Response(
            {
                "todo": [{"key": k, "count": n} for k, n in todo.items() if n],
                "lessons": [
                    {
                        "id": str(x.id),
                        "start": x.start.isoformat(),
                        "end": x.end.isoformat(),
                        "status": x.status,
                        "who": x.learner.user.get_full_name() or x.learner.user.username
                        if x.learner
                        else (x.enquiry.contact.name if x.enquiry else ""),
                        "instructor": x.instructor.get_full_name() or x.instructor.username,
                        "vehicle": x.vehicle.name,
                        "trial": x.kind == Lesson.Kind.TRIAL,
                    }
                    for x in lessons
                ],
            }
        )
