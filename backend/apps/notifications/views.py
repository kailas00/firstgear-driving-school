from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notice


class MyNoticesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Notice.objects.filter(user=request.user)
        return Response(
            {
                "unread": qs.filter(read_at__isnull=True).count(),
                "items": [
                    {
                        "id": str(n.id),
                        "body": n.body,
                        "created_at": n.created_at.isoformat(),
                        "read": n.read_at is not None,
                    }
                    for n in qs[:30]
                ],
            }
        )


class MarkNoticesReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        n = Notice.objects.filter(user=request.user, read_at__isnull=True).update(read_at=timezone.now())
        return Response({"marked": n})
