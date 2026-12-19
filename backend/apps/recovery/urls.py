from django.urls import path

from .views import (
    InstructorUnavailabilityView,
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
    path(
        "recovery/instructor-unavailability",
        InstructorUnavailabilityView.as_view(),
        name="recovery-instructor-unavailability",
    ),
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
