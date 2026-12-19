from rest_framework import viewsets

from apps.accounts.models import User
from apps.core.permissions import HasRole, ReadRolesWriteRoles

from .models import Enquiry, Learner
from .serializers import EnquirySerializer, LearnerSerializer


class EnquiryViewSet(viewsets.ModelViewSet):
    queryset = Enquiry.objects.select_related("course_interest").all()
    serializer_class = EnquirySerializer
    permission_classes = [
        ReadRolesWriteRoles(
            read_roles=[User.Role.STAFF, User.Role.OWNER],
            write_roles=[User.Role.STAFF, User.Role.OWNER],
        )
    ]


class LearnerViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Learner.objects.select_related("user").all()
    serializer_class = LearnerSerializer
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER)]
