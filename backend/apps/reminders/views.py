from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.audit import verify_cron_secret

from .services import send_due_reminders


@method_decorator(csrf_exempt, name="dispatch")
class LessonRemindersCronView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        if not verify_cron_secret(request):
            return Response(
                {"detail": "Invalid cron secret."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(send_due_reminders())
