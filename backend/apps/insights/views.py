from datetime import date, datetime, time, timedelta

from django.db.models import OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.billing.models import Payment
from apps.core.permissions import IsOwner
from apps.crm.reports import crm_summary
from apps.fleet.fuel import fuel_estimate_by_vehicle
from apps.fleet.models import FuelLog, ServiceRecord, Vehicle
from apps.lessons.models import Lesson
from apps.licensing.models import TestAttempt


def _parse_dates(request) -> tuple[date, date] | tuple[None, None]:
    today = timezone.localdate()
    raw_from = request.query_params.get("from")
    raw_to = request.query_params.get("to")
    try:
        start = date.fromisoformat(raw_from) if raw_from else today - timedelta(days=29)
        end = date.fromisoformat(raw_to) if raw_to else today
    except ValueError:
        return None, None
    return start, end


class InsightsSummaryView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        start, end = _parse_dates(request)
        if start is None or end is None:
            return Response(
                {"detail": "from and to must be valid YYYY-MM-DD dates."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tz = timezone.get_current_timezone()
        start_dt = timezone.make_aware(datetime.combine(start, time.min), tz)
        end_dt = timezone.make_aware(datetime.combine(end, time.max), tz)
        days = max(1, (end - start).days + 1)

        # Revenue by course (DB aggregate)
        revenue_rows = list(
            Payment.objects.filter(
                received_at__gte=start_dt,
                received_at__lte=end_dt,
                invoice__enrollment__course__isnull=False,
            )
            .values("invoice__enrollment__course__name")
            .annotate(total_paise=Coalesce(Sum("amount_paise"), 0))
            .order_by("-total_paise")
        )
        total_revenue = sum(int(r["total_paise"] or 0) for r in revenue_rows)

        # Car costs: FuelLog + ServiceRecord per vehicle (DB aggregates)
        fuel_by_vehicle = {
            r["vehicle_id"]: int(r["total"] or 0)
            for r in FuelLog.objects.filter(filled_on__gte=start, filled_on__lte=end)
            .values("vehicle_id")
            .annotate(total=Coalesce(Sum("cost_paise"), 0))
        }
        service_by_vehicle = {
            r["vehicle_id"]: int(r["total"] or 0)
            for r in ServiceRecord.objects.filter(serviced_on__gte=start, serviced_on__lte=end)
            .values("vehicle_id")
            .annotate(total=Coalesce(Sum("cost_paise"), 0))
        }

        # Utilisation per vehicle: scheduled + completed hours / (14 * days)
        available_hours = 14.0 * days
        lesson_rows = list(
            Lesson.objects.filter(
                status__in=[Lesson.Status.SCHEDULED, Lesson.Status.COMPLETED],
                start__gte=start_dt,
                start__lte=end_dt,
            ).values("vehicle_id", "start", "end")
        )
        hours_by_vehicle: dict = {}
        for row in lesson_rows:
            dur_hours = (row["end"] - row["start"]).total_seconds() / 3600.0
            hours_by_vehicle[row["vehicle_id"]] = hours_by_vehicle.get(row["vehicle_id"], 0.0) + dur_hours

        vehicles = list(Vehicle.objects.order_by("name").values("id", "name"))
        car_costs = [
            {
                "vehicle_id": str(v["id"]),
                "vehicle_name": v["name"],
                "value": fuel_by_vehicle.get(v["id"], 0) + service_by_vehicle.get(v["id"], 0),
                "unit": "paise",
                "note": "Fuel + service records",
            }
            for v in vehicles
        ]
        utilisation = [
            {
                "vehicle_id": str(v["id"]),
                "vehicle_name": v["name"],
                "value": round((hours_by_vehicle.get(v["id"], 0.0) / available_hours) * 100.0, 1),
                "unit": "pct",
                "note": f"Scheduled + completed / {available_hours:.0f}h available",
            }
            for v in vehicles
        ]

        # First-try pass rate (earliest non-pending TestAttempt per licence)
        first_result_sq = (
            TestAttempt.objects.filter(
                licence_id=OuterRef("licence_id"),
                result__in=[TestAttempt.Result.PASSED, TestAttempt.Result.FAILED],
            )
            .order_by("test_date", "created_at")
            .values("result")[:1]
        )
        first_attempts = list(
            TestAttempt.objects.filter(
                result__in=[TestAttempt.Result.PASSED, TestAttempt.Result.FAILED]
            )
            .values("licence_id")
            .distinct()
            .annotate(first_result=Subquery(first_result_sq))
        )
        total_tested = len(first_attempts)
        passed_first = sum(
            1 for row in first_attempts if row["first_result"] == TestAttempt.Result.PASSED
        )
        pass_rate = round((passed_first / total_tested) * 100.0, 1) if total_tested else None

        # Reuse CRM summary directly
        crm = crm_summary(start, end)

        fuel_est = fuel_estimate_by_vehicle(start, end)
        top_fuel = sorted(fuel_est["vehicles"], key=lambda x: -x["est_cost_paise"])[:5]

        return Response(
            {
                "fuel_estimate_30d_paise": fuel_est["totals"]["est_cost_paise"],
                "fuel_by_vehicle": top_fuel,
                "from": start.isoformat(),
                "to": end.isoformat(),
                "revenue_total": {
                    "value": total_revenue,
                    "unit": "paise",
                    "note": "Net payments received in range",
                },
                "revenue_by_course": [
                    {
                        "course": r["invoice__enrollment__course__name"],
                        "value": int(r["total_paise"] or 0),
                        "unit": "paise",
                        "note": "Payments received",
                    }
                    for r in revenue_rows
                ],
                "car_costs": car_costs,
                "car_costs_records": sum(
                    1 for v in vehicles if fuel_by_vehicle.get(v["id"]) or service_by_vehicle.get(v["id"])
                ),
                "utilisation": utilisation,
                "first_try_pass_rate": {
                    "value": pass_rate,
                    "sample_size": total_tested,
                    "unit": "pct",
                    "note": (
                        f"{passed_first} of {total_tested} learners passed first attempt"
                        if total_tested
                        else "No completed driving tests yet"
                    ),
                },
                "conversion": {
                    "value": crm["total_enquiries"],
                    "unit": "enquiries",
                    "note": "Reused from CRM summary",
                    "by_source": crm["by_source"],
                },
            }
        )
