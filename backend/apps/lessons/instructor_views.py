from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import InstructorProfile, User
from apps.core.permissions import HasRole

from .models import Lesson
from .serializers import LessonSerializer

SHIFT_HOURS = {
    InstructorProfile.Shift.MORNING: "06:00 – 13:00",
    InstructorProfile.Shift.EVENING: "13:00 – 20:00",
    InstructorProfile.Shift.BOTH: "06:00 – 20:00",
}


class InstructorOverviewView(APIView):
    """Single source of truth for an instructor's dashboard, today view, and pickup map."""

    permission_classes = [HasRole(User.Role.INSTRUCTOR)]

    def get(self, request):
        user = request.user
        today = timezone.localdate()
        week_end = today + timedelta(days=7)
        profile = InstructorProfile.objects.filter(user=user).first()

        base_qs = Lesson.objects.select_related(
            "learner__user",
            "learner__pickup_stop",
            "enquiry__contact",
            "instructor",
            "vehicle",
            "enrollment",
            "report",
        ).filter(instructor=user)

        today_qs = list(
            base_qs.filter(start__date=today).order_by("start")
        )
        upcoming_qs = list(
            base_qs.filter(
                start__date__gt=today,
                start__date__lte=week_end,
                status__in=(Lesson.Status.SCHEDULED, Lesson.Status.ATTENDED),
            ).order_by("start")[:20]
        )
        trials_qs = list(
            base_qs.filter(
                kind=Lesson.Kind.TRIAL,
                start__date__gte=today,
                status__in=(Lesson.Status.SCHEDULED, Lesson.Status.ATTENDED),
            ).order_by("start")[:10]
        )

        # Unique vehicles assigned to today's and upcoming lessons
        seen_vehicles: dict = {}
        for lesson in today_qs + upcoming_qs:
            v = lesson.vehicle
            if v.id not in seen_vehicles:
                seen_vehicles[v.id] = {
                    "id": str(v.id),
                    "name": v.name,
                    "registration_number": v.registration_number,
                    "vehicle_type": v.vehicle_type,
                    "make_model": v.make_model,
                    "status": v.status,
                    "is_dual_control": v.is_dual_control,
                    "odometer_km": v.odometer_km,
                }

        ctx = {"request": request, "today": today}
        today_data = LessonSerializer(today_qs, many=True, context=ctx).data
        upcoming_data = LessonSerializer(upcoming_qs, many=True, context=ctx).data
        trials_data = LessonSerializer(trials_qs, many=True, context=ctx).data

        # Pick map stops from today first; fall back to upcoming 7 days if today has none.
        map_source = "none"
        candidate_rows = []
        if any(row["pickup_lat"] is not None and row["pickup_lng"] is not None for row in today_data):
            map_source = "today"
            candidate_rows = today_data
        elif any(row["pickup_lat"] is not None and row["pickup_lng"] is not None for row in upcoming_data):
            map_source = "upcoming"
            candidate_rows = upcoming_data

        map_stops = []
        for row in candidate_rows:
            if row["pickup_lat"] is not None and row["pickup_lng"] is not None:
                map_stops.append(
                    {
                        "order": len(map_stops) + 1,
                        "lesson_id": row["id"],
                        "learner_name": row["learner_name"],
                        "kind": row["kind"],
                        "status": row["status"],
                        "start": row["start"],
                        "vehicle_name": row["vehicle_name"],
                        "vehicle_registration": row["vehicle_registration"],
                        "pickup_address": row["pickup_address"] or row["pickup_stop_name"] or "Assigned stop",
                        "pickup_mode": row["pickup_mode"],
                        "lat": row["pickup_lat"],
                        "lng": row["pickup_lng"],
                    }
                )

        shift = profile.shift if profile else InstructorProfile.Shift.BOTH
        today_completed = sum(1 for l in today_qs if l.status == Lesson.Status.COMPLETED)
        today_pending = sum(
            1
            for l in today_qs
            if l.status in (Lesson.Status.SCHEDULED, Lesson.Status.ATTENDED)
        )
        today_pickups = sum(
            1
            for row in today_data
            if row["pickup_required"] or (row["pickup_lat"] is not None and row["pickup_lng"] is not None)
        )

        return Response(
            {
                "today": today.isoformat(),
                "instructor": {
                    "name": user.get_full_name() or user.username,
                    "username": user.username,
                    "shift": shift,
                    "shift_hours": SHIFT_HOURS.get(shift, "06:00 – 20:00"),
                    "teaches_car": profile.teaches_car if profile else True,
                    "teaches_scooter": profile.teaches_scooter if profile else False,
                },
                "assigned_vehicles": list(seen_vehicles.values()),
                "depot": {"name": settings.SCHOOL_NAME, "lat": settings.SCHOOL_LAT, "lng": settings.SCHOOL_LNG},
                "summary": {
                    "today_total": len(today_data),
                    "today_completed": today_completed,
                    "today_pending": today_pending,
                    "today_pickups": today_pickups,
                    "upcoming_total": len(upcoming_data),
                    "trials_total": len(trials_data),
                },
                "today_lessons": today_data,
                "upcoming_lessons": upcoming_data,
                "trials": trials_data,
                "map_source": map_source,
                "map_stops": map_stops,
            }
        )
