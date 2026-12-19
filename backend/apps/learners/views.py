from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.permissions import HasRole

from .models import Learner
from .serializers import LearnerSerializer


class LearnerViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Learner.objects.select_related("user").all()
    serializer_class = LearnerSerializer
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER)]


class LearnerOverviewView(APIView):
    """GET /api/learners/overview: one row per learner with what staff need at a glance."""

    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER)]

    def get(self, request):
        from django.db.models import Sum
        from django.utils import timezone

        from apps.billing.models import Invoice, Payment
        from apps.lessons.booking import hours_used, sync_enrollment_used
        from apps.lessons.models import Lesson

        from .models import Enrollment

        now = timezone.now()
        paid = {
            row["invoice_id"]: row["s"]
            for row in Payment.objects.values("invoice_id").annotate(s=Sum("amount_paise"))
        }
        due_by_learner: dict = {}
        for inv in Invoice.objects.exclude(status__in=[Invoice.Status.DRAFT, Invoice.Status.VOID]).only(
            "id", "learner_id", "total_paise"
        ):
            due_by_learner[inv.learner_id] = due_by_learner.get(inv.learner_id, 0) + max(
                0, inv.total_paise - int(paid.get(inv.id) or 0)
            )
        next_by_learner: dict = {}
        for lesson in Lesson.objects.filter(status=Lesson.Status.SCHEDULED, start__gte=now).order_by("start"):
            next_by_learner.setdefault(lesson.learner_id, lesson)

        rows = []
        for learner in Learner.objects.select_related("user").order_by("user__first_name", "user__last_name"):
            enrollment = (
                Enrollment.objects.select_related("course")
                .filter(learner=learner, status=Enrollment.Status.ACTIVE)
                .order_by("-start_date")
                .first()
            )
            done = sync_enrollment_used(enrollment) if enrollment else 0
            booked = hours_used(enrollment, statuses=(Lesson.Status.SCHEDULED,)) if enrollment else 0
            nxt = next_by_learner.get(learner.id)
            rows.append(
                {
                    "id": str(learner.id),
                    "full_name": learner.user.get_full_name() or learner.user.username,
                    "phone": learner.user.phone,
                    "area": (learner.pickup_address or "").split(",")[0].strip(),
                    "prefers_female_instructor": learner.prefers_female_instructor,
                    "course_name": enrollment.course.name if enrollment else "",
                    "hours_done": done,
                    "hours_booked": booked,
                    "hours_total": enrollment.lessons_total if enrollment else 0,
                    "fees_due_paise": due_by_learner.get(learner.id, 0),
                    "next_session": {"start": nxt.start.isoformat(), "end": nxt.end.isoformat()} if nxt else None,
                }
            )
        return Response(rows)
