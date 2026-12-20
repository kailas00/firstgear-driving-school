from django.urls import path

from .route_views import (
    MyPickupUpdateView,
    OnMyWayView,
    PickupRouteDetailView,
    PickupRouteListCreateView,
    RoadRouteView,
    SimulateStepView,
)
from .demo_live import DemoLiveView
from .views import LessonLatestPingView, LessonPingView

urlpatterns = [
    path("tracking/demo/live", DemoLiveView.as_view(), name="tracking-demo-live"),
    path("tracking/road-route", RoadRouteView.as_view(), name="tracking-road-route"),
    path("tracking/routes", PickupRouteListCreateView.as_view(), name="tracking-routes"),
    path(
        "tracking/routes/<uuid:route_id>",
        PickupRouteDetailView.as_view(),
        name="tracking-route-detail",
    ),
    path("learners/me/pickup", MyPickupUpdateView.as_view(), name="learner-me-pickup"),
    path(
        "tracking/lessons/<uuid:lesson_id>/ping",
        LessonPingView.as_view(),
        name="tracking-lesson-ping",
    ),
    path(
        "tracking/lessons/<uuid:lesson_id>/latest",
        LessonLatestPingView.as_view(),
        name="tracking-lesson-latest",
    ),
    path(
        "tracking/lessons/<uuid:lesson_id>/on-my-way",
        OnMyWayView.as_view(),
        name="tracking-lesson-on-my-way",
    ),
    path(
        "tracking/lessons/<uuid:lesson_id>/simulate-step",
        SimulateStepView.as_view(),
        name="tracking-lesson-simulate-step",
    ),
]
