import csv
import uuid
from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.audit import log_audit
from apps.core.csv import safe_csv_cell
from apps.core.permissions import HasRole, IsOwner, IsStaffOrOwner
from apps.fleet.fuel import fuel_estimate_by_vehicle
from apps.recovery.maintenance import RECEIPT_MAX_BYTES, detect_receipt_type

from .models import Expense, PayrollLine, PayrollRun
from .services import (
    compute_payroll_amount_paise,
    generate_payroll_run,
    revenue_by_course,
    vehicle_costs,
)


def _parse_range(request) -> tuple[date, date]:
    today = timezone.localdate()
    default_start = today.replace(day=1)
    raw_from = request.query_params.get("from")
    raw_to = request.query_params.get("to")
    try:
        start = date.fromisoformat(raw_from) if raw_from else default_start
        end = date.fromisoformat(raw_to) if raw_to else today
    except ValueError:
        return default_start, today
    return start, end


class RevenueReportView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        start, end = _parse_range(request)
        return Response({"from": start.isoformat(), "to": end.isoformat(), "courses": revenue_by_course(start, end)})


class RevenueCsvView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        start, end = _parse_range(request)
        rows = revenue_by_course(start, end)
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="revenue-{start}-{end}.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "Course",
                "Enrolments",
                "Invoiced (paise)",
                "Discounts (paise)",
                "Refunds (paise)",
                "Collected (paise)",
                "Outstanding (paise)",
                "Govt Fees (paise)",
                "Share (%)",
            ]
        )
        for r in rows:
            writer.writerow(
                [
                    safe_csv_cell(r["course_name"]),
                    r["enrolments"],
                    r["invoiced_paise"],
                    r["discounts_paise"],
                    r["refunds_paise"],
                    r["collected_paise"],
                    r["outstanding_paise"],
                    r["govt_fees_paise"],
                    r["share_pct"],
                ]
            )
        return response


class VehicleCostsReportView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        start, end = _parse_range(request)
        return Response({"from": start.isoformat(), "to": end.isoformat(), "vehicles": vehicle_costs(start, end)})


class FuelEstimateReportView(APIView):
    """Estimated fuel cost per vehicle. Default window is the last 30 days."""

    permission_classes = [IsStaffOrOwner]

    def get(self, request):
        today = timezone.localdate()
        try:
            raw_start, raw_end = request.query_params.get("start"), request.query_params.get("end")
            start = date.fromisoformat(raw_start) if raw_start else today - timedelta(days=29)
            end = date.fromisoformat(raw_end) if raw_end else today
        except ValueError:
            return Response({"detail": "start and end must be YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(fuel_estimate_by_vehicle(start, end))


class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = [
            "id",
            "category",
            "vehicle",
            "amount_paise",
            "date",
            "description",
            "receipt_path",
            "created_at",
        ]
        read_only_fields = ["id", "receipt_path", "created_at"]


class ExpenseListCreateView(APIView):
    parser_classes = [MultiPartParser, JSONParser]
    permission_classes = [IsStaffOrOwner]

    def get(self, request):
        start, end = _parse_range(request)
        qs = Expense.objects.filter(is_deleted=False, date__gte=start, date__lte=end)
        cat = request.query_params.get("category")
        if cat:
            qs = qs.filter(category=cat.upper())
        return Response(ExpenseSerializer(qs, many=True).data)

    def post(self, request):
        serializer = ExpenseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        receipt_path = ""
        upload = request.FILES.get("receipt")
        if upload is not None:
            raw = upload.read()
            if len(raw) > RECEIPT_MAX_BYTES:
                return Response(
                    {"detail": "Receipt exceeds 5 MB limit."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            detected = detect_receipt_type(raw)
            if detected is None:
                return Response(
                    {"detail": "Only valid PDF, JPEG, or PNG receipts are allowed."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            _, ext = detected
            exp_dir = Path(settings.MEDIA_ROOT) / "expenses"
            exp_dir.mkdir(parents=True, exist_ok=True)
            fname = f"{uuid.uuid4()}{ext}"
            (exp_dir / fname).write_bytes(raw)
            receipt_path = f"expenses/{fname}"

        expense = serializer.save(created_by=request.user, receipt_path=receipt_path)
        log_audit(
            request.user,
            "EXPENSE_CREATED",
            "Expense",
            str(expense.id),
            request=request,
            metadata={"category": expense.category, "amount_paise": expense.amount_paise},
        )
        return Response(ExpenseSerializer(expense).data, status=status.HTTP_201_CREATED)


class ExpenseDetailView(APIView):
    permission_classes = [IsOwner]

    def delete(self, request, expense_id):
        expense = get_object_or_404(Expense, pk=expense_id, is_deleted=False)
        expense.is_deleted = True
        expense.save(update_fields=["is_deleted", "updated_at"])
        log_audit(request.user, "EXPENSE_DELETED", "Expense", str(expense.id), request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


def _serialize_run(run: PayrollRun) -> dict:
    return {
        "id": str(run.id),
        "period_start": run.period_start.isoformat(),
        "period_end": run.period_end.isoformat(),
        "status": run.status,
        "approved_at": run.approved_at.isoformat() if run.approved_at else None,
        "lines": [
            {
                "id": str(line.id),
                "instructor_id": str(line.instructor_id),
                "instructor_name": line.instructor.get_full_name() or line.instructor.username,
                "completed_lessons": line.completed_lessons,
                "trial_lessons": line.trial_lessons,
                "minutes": line.minutes,
                "rate_paise_snapshot": line.rate_paise_snapshot,
                "additional_paise": line.additional_paise,
                "amount_paise": line.amount_paise,
                "note": line.note,
            }
            for line in run.lines.select_related("instructor").all()
        ],
    }


class PayrollListView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        runs = PayrollRun.objects.all()
        return Response([_serialize_run(r) for r in runs])


class PayrollGenerateView(APIView):
    permission_classes = [IsOwner]

    def post(self, request):
        try:
            start = date.fromisoformat(str(request.data.get("period_start")))
            end = date.fromisoformat(str(request.data.get("period_end")))
            run = generate_payroll_run(start, end)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(_serialize_run(run), status=status.HTTP_201_CREATED)


class PayrollLineUpdateView(APIView):
    permission_classes = [IsOwner]

    def patch(self, request, line_id):
        line = get_object_or_404(PayrollLine.objects.select_related("run"), pk=line_id)
        if line.run.status != PayrollRun.Status.DRAFT:
            return Response(
                {"detail": "Approved or paid payroll runs are immutable."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if "additional_paise" in request.data:
            line.additional_paise = int(request.data["additional_paise"])
        if "note" in request.data:
            line.note = str(request.data["note"] or "")
        line.amount_paise = compute_payroll_amount_paise(
            line.minutes, line.rate_paise_snapshot, line.additional_paise
        )
        line.save(update_fields=["additional_paise", "note", "amount_paise", "updated_at"])
        return Response({"id": str(line.id), "amount_paise": line.amount_paise, "note": line.note})


class PayrollApproveView(APIView):
    permission_classes = [IsOwner]

    def post(self, request, run_id):
        run = get_object_or_404(PayrollRun, pk=run_id)
        if run.status != PayrollRun.Status.DRAFT:
            return Response(
                {"detail": "Only DRAFT payroll runs can be approved."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        run.status = PayrollRun.Status.APPROVED
        run.approved_by = request.user
        run.approved_at = timezone.now()
        run.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
        log_audit(request.user, "PAYROLL_APPROVED", "PayrollRun", str(run.id), request=request)
        return Response(_serialize_run(run))


class PayrollMarkPaidView(APIView):
    permission_classes = [IsOwner]

    def post(self, request, run_id):
        run = get_object_or_404(PayrollRun, pk=run_id)
        if run.status != PayrollRun.Status.APPROVED:
            return Response(
                {"detail": "Only APPROVED payroll runs can be marked paid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        run.status = PayrollRun.Status.PAID
        run.save(update_fields=["status", "updated_at"])
        log_audit(request.user, "PAYROLL_PAID", "PayrollRun", str(run.id), request=request)
        return Response(_serialize_run(run))


class MyPayrollView(APIView):
    permission_classes = [HasRole(User.Role.INSTRUCTOR)]

    def get(self, request):
        lines = PayrollLine.objects.select_related("run").filter(
            instructor=request.user,
            run__status__in=(PayrollRun.Status.APPROVED, PayrollRun.Status.PAID),
        )
        return Response(
            [
                {
                    "id": str(l.id),
                    "period_start": l.run.period_start.isoformat(),
                    "period_end": l.run.period_end.isoformat(),
                    "status": l.run.status,
                    "completed_lessons": l.completed_lessons,
                    "trial_lessons": l.trial_lessons,
                    "minutes": l.minutes,
                    "rate_paise_snapshot": l.rate_paise_snapshot,
                    "additional_paise": l.additional_paise,
                    "amount_paise": l.amount_paise,
                    "note": l.note,
                }
                for l in lines
            ]
        )
