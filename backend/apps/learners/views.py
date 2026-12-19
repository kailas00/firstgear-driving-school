from rest_framework import viewsets

from apps.accounts.models import User
from apps.core.permissions import HasRole

from .models import Learner
from .serializers import LearnerSerializer


class LearnerViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Learner.objects.select_related("user").all()
    serializer_class = LearnerSerializer
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER)]
