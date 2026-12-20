from django.urls import path

from .views import (
    ExpenseDetailView,
    ExpenseListCreateView,
    FuelEstimateReportView,
    MyPayrollView,
    PayrollApproveView,
    PayrollGenerateView,
    PayrollLineUpdateView,
    PayrollListView,
    PayrollMarkPaidView,
    RevenueCsvView,
    RevenueReportView,
    VehicleCostsReportView,
)

urlpatterns = [
    path("reports/revenue", RevenueReportView.as_view(), name="reports-revenue"),
    path("reports/revenue.csv", RevenueCsvView.as_view(), name="reports-revenue-csv"),
    path("reports/vehicles", VehicleCostsReportView.as_view(), name="reports-vehicles"),
    path("reports/fuel-estimate", FuelEstimateReportView.as_view(), name="reports-fuel-estimate"),
    path("reports/expenses", ExpenseListCreateView.as_view(), name="reports-expenses"),
    path("reports/expenses/<uuid:expense_id>", ExpenseDetailView.as_view(), name="reports-expense-detail"),
    path("reports/payroll", PayrollListView.as_view(), name="reports-payroll"),
    path("reports/payroll/generate", PayrollGenerateView.as_view(), name="reports-payroll-generate"),
    path("reports/payroll/lines/<uuid:line_id>", PayrollLineUpdateView.as_view(), name="reports-payroll-line"),
    path("reports/payroll/<uuid:run_id>/approve", PayrollApproveView.as_view(), name="reports-payroll-approve"),
    path("reports/payroll/<uuid:run_id>/mark-paid", PayrollMarkPaidView.as_view(), name="reports-payroll-mark-paid"),
    path("reports/payroll/mine", MyPayrollView.as_view(), name="reports-payroll-mine"),
]
