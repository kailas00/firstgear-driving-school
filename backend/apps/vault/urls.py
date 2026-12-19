from django.urls import path
from rest_framework.routers import DefaultRouter

from .requirement_views import (
    ApplicableRequirementsView,
    DocumentRequirementConfigViewSet,
    DocumentStatusUpdateView,
    EnrollmentChecklistView,
    MissingDocumentsView,
)
from .views import DocumentViewSet, EraseLearnerDocumentsView

router = DefaultRouter(trailing_slash=False)
router.register("vault/documents", DocumentViewSet, basename="vault-document")
router.register(
    "vault/requirement-config",
    DocumentRequirementConfigViewSet,
    basename="vault-requirement-config",
)

urlpatterns = [
    path(
        "vault/requirements",
        ApplicableRequirementsView.as_view(),
        name="vault-requirements",
    ),
    path(
        "vault/checklist/<uuid:enrollment_id>",
        EnrollmentChecklistView.as_view(),
        name="vault-checklist",
    ),
    path(
        "vault/missing",
        MissingDocumentsView.as_view(),
        name="vault-missing",
    ),
    path(
        "vault/documents/<uuid:document_id>/status",
        DocumentStatusUpdateView.as_view(),
        name="vault-document-status",
    ),
    path(
        "vault/learners/<uuid:learner_id>/erase",
        EraseLearnerDocumentsView.as_view(),
        name="vault-learner-erase",
    ),
    *router.urls,
]
