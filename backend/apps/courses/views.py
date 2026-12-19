from rest_framework import viewsets

from apps.accounts.models import User
from apps.core.permissions import ReadRolesWriteRoles

from .models import Course
from .serializers import CourseSerializer


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all().order_by("code")
    serializer_class = CourseSerializer
    permission_classes = [
        ReadRolesWriteRoles(
            read_roles=User.Role.values,
            write_roles=[User.Role.OWNER],
        )
    ]
