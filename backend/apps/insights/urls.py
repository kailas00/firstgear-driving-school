from django.urls import path

from .home import OfficeHomeView
from .views import InsightsSummaryView

urlpatterns = [
    path("home", OfficeHomeView.as_view(), name="office-home"),
    path("insights/summary", InsightsSummaryView.as_view(), name="insights-summary"),
]
