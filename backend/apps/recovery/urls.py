from django.urls import path

from .time_off import TimeOffDecideView, TimeOffDetailView, TimeOffView
from .views import (
    MaintenanceAppointmentCreateView,
    MaintenanceCompleteView,
    MaintenanceListView,
    RecoveryPlanApproveView,
    RecoveryPlanDetailView,
    RecoveryPlanListView,
    RecoveryPlanReportView,
)

urlpatterns = [
    path("recovery/maintenance", MaintenanceListView.as_view(), name="recovery-maintenance-list"),
    path(
        "recovery/maintenance/<uuid:task_id>/complete",
        MaintenanceCompleteView.as_view(),
        name="recovery-maintenance-complete",
    ),
    path(
        "recovery/maintenance/appointments",
        MaintenanceAppointmentCreateView.as_view(),
        name="recovery-maintenance-appointments",
    ),
    path("recovery/time-off", TimeOffView.as_view(), name="time-off"),
    path("recovery/time-off/<uuid:pk>", TimeOffDetailView.as_view(), name="time-off-detail"),
    path("recovery/time-off/<uuid:pk>/decide", TimeOffDecideView.as_view(), name="time-off-decide"),
    path("recovery/plans", RecoveryPlanListView.as_view(), name="recovery-plans-list"),
    path("recovery/plans/<uuid:plan_id>", RecoveryPlanDetailView.as_view(), name="recovery-plan-detail"),
    path(
        "recovery/plans/<uuid:plan_id>/approve",
        RecoveryPlanApproveView.as_view(),
        name="recovery-plan-approve",
    ),
    path(
        "recovery/plans/<uuid:plan_id>/report",
        RecoveryPlanReportView.as_view(),
        name="recovery-plan-report",
    ),
]
