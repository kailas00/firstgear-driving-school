from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.tracking.models import LocationPing


class Command(BaseCommand):
    help = "Delete location pings older than 24 hours for learner privacy."

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(hours=24)
        deleted, _ = LocationPing.objects.filter(recorded_at__lt=cutoff).delete()
        self.stdout.write(self.style.SUCCESS(f"Deleted {deleted} old location pings."))
