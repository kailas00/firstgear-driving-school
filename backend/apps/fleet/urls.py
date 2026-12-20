from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    BreakdownViewSet,
    FleetAlertsCronView,
    FleetAlertsView,
    FuelLogViewSet,
    MechanicContactViewSet,
    TrafficFineViewSet,
    VehicleViewSet,
)

router = DefaultRouter(trailing_slash=False)
router.register("vehicles", VehicleViewSet, basename="vehicle")
router.register("fleet/breakdowns", BreakdownViewSet, basename="fleet-breakdown")
router.register("fleet/fines", TrafficFineViewSet, basename="fleet-fine")
router.register("fleet/fuel-logs", FuelLogViewSet, basename="fleet-fuel-log")
router.register("fleet/mechanics", MechanicContactViewSet, basename="fleet-mechanic")

urlpatterns = [
    path("fleet/alerts", FleetAlertsView.as_view(), name="fleet-alerts"),
    path("cron/fleet-alerts", FleetAlertsCronView.as_view(), name="cron-fleet-alerts"),
    *router.urls,
]
