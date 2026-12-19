"""Pure calculation and DB aggregation helpers for financial reports & payroll.

Payroll Rules:
1. Count lessons with status=COMPLETED in [period_start, period_end], INCLUDING free trials.
2. Delivered minutes = (actual_end - started_at) when both exist, else (end - start).
3. Base pay = round((minutes / 60) * instructor.hourly_rate_paise) snapshotted at generation.
4. CANCELLED, LATE_CANCELLED, NO_SHOW, and SCHOOL_CANCELLED lessons pay 0.
5. Overlapping PayrollRun periods for the same instructor are refused.
6. Approved runs are immutable; adjustments go into a subsequent run.
"""
from datetime import date

from django.db import transaction
from django.db.models import Count, Q, Sum, Value
from django.db.models.functions import Coalesce

from apps.accounts.models import InstructorProfile
from apps.billing.models import Invoice, Payment
from apps.courses.models import Course
from apps.fleet.models import Breakdown, FuelLog, ServiceRecord, Vehicle
from apps.lessons.models import Lesson

from .models import Expense, PayrollLine, PayrollRun


def compute_payroll_amount_paise(minutes: int, hourly_rate_paise: int, additional_paise: int = 0) -> int:
    base = round((max(minutes, 0) / 60.0) * max(hourly_rate_paise, 0))
    return base + int(additional_paise or 0)


def revenue_by_course(start: date, end: date) -> list[dict]:
    """Aggregate school revenue per course (excludes VOID invoices and keeps RTO fees separate)."""
    courses = list(Course.objects.all().order_by("name"))
    total_school_collected = 0
    rows = []

    for course in courses:
        inv_qs = Invoice.objects.filter(
            enrollment__course=course,
            created_at__date__gte=start,
            created_at__date__lte=end,
        ).exclude(status=Invoice.Status.VOID)
        inv_agg = inv_qs.aggregate(
            enrolments=Count("enrollment_id", distinct=True),
            invoiced=Coalesce(Sum("subtotal_paise"), Value(0)),
            gst=Coalesce(Sum("gst_paise"), Value(0)),
            govt_fee=Coalesce(Sum("govt_fee_paise"), Value(0)),
            total=Coalesce(Sum("total_paise"), Value(0)),
        )
        pay_agg = Payment.objects.filter(
            invoice__in=inv_qs,
        ).aggregate(
            collected=Coalesce(Sum("amount_paise"), Value(0)),
            refunds=Coalesce(Sum("amount_paise", filter=Q(amount_paise__lt=0)), Value(0)),
        )
        school_invoiced = inv_agg["invoiced"] + inv_agg["gst"]
        collected = pay_agg["collected"]
        # School revenue excludes govt_fee_paise
        outstanding = max(school_invoiced - max(collected, 0), 0)
        total_school_collected += max(collected, 0)
        rows.append(
            {
                "course_id": str(course.id),
                "course_name": course.name,
                "enrolments": inv_agg["enrolments"],
                "invoiced_paise": school_invoiced,
                "discounts_paise": 0,
                "refunds_paise": abs(pay_agg["refunds"]),
                "collected_paise": collected,
                "outstanding_paise": outstanding,
                "govt_fees_paise": inv_agg["govt_fee"],
            }
        )

    for row in rows:
        row["share_pct"] = (
            round((max(row["collected_paise"], 0) / total_school_collected) * 100, 1)
            if total_school_collected > 0
            else 0.0
        )
    return rows


def vehicle_costs(start: date, end: date) -> list[dict]:
    """Per-vehicle cost report without double-counting FuelLog/ServiceRecord against Expense."""
    rows = []
    for vehicle in Vehicle.objects.all().order_by("name"):
        fuel = FuelLog.objects.filter(
            vehicle=vehicle, filled_on__gte=start, filled_on__lte=end
        ).aggregate(total=Coalesce(Sum("cost_paise"), Value(0)))["total"]
        service = ServiceRecord.objects.filter(
            vehicle=vehicle, serviced_on__gte=start, serviced_on__lte=end
        ).aggregate(total=Coalesce(Sum("cost_paise"), Value(0)))["total"]

        # Only add Expense rows for categories NOT already represented by fleet logs
        # (plus FUEL/MAINTENANCE only if corresponding fleet log total is 0).
        exp_qs = Expense.objects.filter(
            vehicle=vehicle, is_deleted=False, date__gte=start, date__lte=end
        )
        insurance = exp_qs.filter(category=Expense.Category.INSURANCE).aggregate(
            total=Coalesce(Sum("amount_paise"), Value(0))
        )["total"]
        repairs = exp_qs.filter(category=Expense.Category.REPAIR).aggregate(
            total=Coalesce(Sum("amount_paise"), Value(0))
        )["total"]
        other = exp_qs.exclude(
            category__in=(
                Expense.Category.FUEL,
                Expense.Category.MAINTENANCE,
                Expense.Category.INSURANCE,
                Expense.Category.REPAIR,
            )
        ).aggregate(total=Coalesce(Sum("amount_paise"), Value(0)))["total"]

        if fuel == 0:
            fuel = exp_qs.filter(category=Expense.Category.FUEL).aggregate(
                total=Coalesce(Sum("amount_paise"), Value(0))
            )["total"]
        if service == 0:
            service = exp_qs.filter(category=Expense.Category.MAINTENANCE).aggregate(
                total=Coalesce(Sum("amount_paise"), Value(0))
            )["total"]

        total_cost = fuel + service + insurance + repairs + other
        downtime_hours = 0.0
        for bd in Breakdown.objects.filter(
            vehicle=vehicle, reported_at__date__gte=start, reported_at__date__lte=end
        ):
            if bd.resolved_at and bd.resolved_at > bd.reported_at:
                downtime_hours += (bd.resolved_at - bd.reported_at).total_seconds() / 3600.0

        lesson_minutes = 0
        for l in Lesson.objects.filter(
            vehicle=vehicle,
            status=Lesson.Status.COMPLETED,
            start__date__gte=start,
            start__date__lte=end,
        ):
            lesson_minutes += l.delivered_minutes or int((l.end - l.start).total_seconds() // 60)
        lesson_hours = round(lesson_minutes / 60.0, 2)
        rows.append(
            {
                "vehicle_id": str(vehicle.id),
                "vehicle_name": vehicle.name,
                "fuel_paise": fuel,
                "service_paise": service,
                "insurance_paise": insurance,
                "repairs_paise": repairs,
                "other_paise": other,
                "total_cost_paise": total_cost,
                "downtime_hours": round(downtime_hours, 2),
                "lesson_hours": lesson_hours,
                "cost_per_lesson_hour_paise": (
                    round(total_cost / lesson_hours) if lesson_hours > 0 else 0
                ),
            }
        )
    return rows


def generate_payroll_run(period_start: date, period_end: date) -> PayrollRun:
    if period_end < period_start:
        raise ValueError("period_end must be on or after period_start.")

    overlapping = PayrollRun.objects.filter(
        period_start__lte=period_end,
        period_end__gte=period_start,
    ).exists()
    if overlapping:
        raise ValueError("A payroll run already overlaps this period.")

    with transaction.atomic():
        run = PayrollRun.objects.create(
            period_start=period_start,
            period_end=period_end,
            status=PayrollRun.Status.DRAFT,
        )
        for prof in InstructorProfile.objects.select_related("user").all():
            lessons = Lesson.objects.filter(
                instructor=prof.user,
                status=Lesson.Status.COMPLETED,
                start__date__gte=period_start,
                start__date__lte=period_end,
            )
            completed_count = 0
            trial_count = 0
            total_minutes = 0
            for lesson in lessons:
                completed_count += 1
                if lesson.kind == Lesson.Kind.TRIAL:
                    trial_count += 1
                if lesson.delivered_minutes is not None:
                    total_minutes += lesson.delivered_minutes
                elif lesson.actual_end and lesson.started_at:
                    total_minutes += max(
                        int((lesson.actual_end - lesson.started_at).total_seconds() // 60), 0
                    )
                else:
                    total_minutes += max(int((lesson.end - lesson.start).total_seconds() // 60), 0)

            amount = compute_payroll_amount_paise(total_minutes, prof.hourly_rate_paise, 0)
            PayrollLine.objects.create(
                run=run,
                instructor=prof.user,
                completed_lessons=completed_count,
                trial_lessons=trial_count,
                minutes=total_minutes,
                rate_paise_snapshot=prof.hourly_rate_paise,
                amount_paise=amount,
            )
        return run
