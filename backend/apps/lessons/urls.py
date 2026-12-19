from django.urls import path
from rest_framework.routers import DefaultRouter

from .credit_views import (
    EnrollmentCreditsAdjustView,
    EnrollmentCreditsView,
    LessonCompleteView,
    LessonPinView,
    LessonStartPinView,
    MyCreditsView,
    SimulatorLogView,
)
from .instructor_views import InstructorOverviewView
from .reschedule_views import MoveLessonView, NeedsNewTimeView
from .waitlist_views import WaitlistLeaveView, WaitlistView
from .views import LearnerProgressView, LessonViewSet, MyProgressView

router = DefaultRouter(trailing_slash=False)
router.register("lessons", LessonViewSet, basename="lesson")

urlpatterns = [
    path("lessons/needs-new-time", NeedsNewTimeView.as_view(), name="lessons-needs-new-time"),
    path("lessons/<uuid:lesson_id>/move", MoveLessonView.as_view(), name="lesson-move"),
    path("lessons/waitlist", WaitlistView.as_view(), name="lessons-waitlist"),
    path("lessons/waitlist/<uuid:entry_id>", WaitlistLeaveView.as_view(), name="lessons-waitlist-leave"),
    path(
        "lessons/instructor/overview",
        InstructorOverviewView.as_view(),
        name="lessons-instructor-overview",
    ),
    path("lessons/credits/me", MyCreditsView.as_view(), name="lessons-credits-me"),
    path("lessons/simulator/log", SimulatorLogView.as_view(), name="lessons-simulator-log"),
    path("lessons/<uuid:lesson_id>/pin", LessonPinView.as_view(), name="lesson-pin"),
    path("lessons/<uuid:lesson_id>/start-pin", LessonStartPinView.as_view(), name="lesson-start-pin"),
    path("lessons/<uuid:lesson_id>/complete", LessonCompleteView.as_view(), name="lesson-complete"),
    path(
        "enrollments/<uuid:enrollment_id>/credits",
        EnrollmentCreditsView.as_view(),
        name="enrollment-credits",
    ),
    path(
        "enrollments/<uuid:enrollment_id>/credits/adjust",
        EnrollmentCreditsAdjustView.as_view(),
        name="enrollment-credits-adjust",
    ),
    path(
        "learners/me/progress",
        MyProgressView.as_view(),
        name="learner-my-progress",
    ),
    path(
        "learners/<uuid:learner_id>/progress",
        LearnerProgressView.as_view(),
        name="learner-progress",
    ),
    *router.urls,
]
