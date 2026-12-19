from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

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


class PublicCourseListView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        courses = Course.objects.filter(is_active=True).order_by("code")
        return Response(CourseSerializer(courses, many=True).data)
