from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import DocumentViewSet, EraseLearnerDocumentsView

router = DefaultRouter(trailing_slash=False)
router.register("vault/documents", DocumentViewSet, basename="vault-document")

urlpatterns = [
    path(
        "vault/learners/<uuid:learner_id>/erase",
        EraseLearnerDocumentsView.as_view(),
        name="vault-learner-erase",
    ),
    *router.urls,
]
