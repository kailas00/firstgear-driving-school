from rest_framework import viewsets

from apps.accounts.models import User
from apps.core.permissions import ReadRolesWriteRoles

from .models import Vehicle
from .serializers import VehicleSerializer


class VehicleViewSet(viewsets.ModelViewSet):
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [
        ReadRolesWriteRoles(
            read_roles=[
                User.Role.STAFF,
                User.Role.OWNER,
                User.Role.MECHANIC,
                User.Role.INSTRUCTOR,
            ],
            write_roles=[User.Role.STAFF, User.Role.OWNER],
        )
    ]
