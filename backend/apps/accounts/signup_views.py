from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import InstructorProfile


class PublicInstructorListView(APIView):
    """Public instructor cards: never expose phone, email, or last name."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        profiles = (
            InstructorProfile.objects.select_related("user")
            .filter(is_active=True, user__is_active=True, show_on_website=True)
            .order_by("user__first_name", "id")
        )
        return Response(
            [
                {
                    "id": str(p.id),
                    "first_name": p.user.first_name or p.user.username,
                    "public_bio": p.public_bio,
                    "teaches_car": p.teaches_car,
                    "teaches_scooter": p.teaches_scooter,
                    "gender": p.user.gender,
                }
                for p in profiles
            ]
        )
