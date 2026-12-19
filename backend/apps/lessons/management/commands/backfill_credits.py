from django.core.management.base import BaseCommand

from apps.learners.models import Enrollment
from apps.lessons.credits import grant_for_enrollment
from apps.lessons.models import CreditEntry, Lesson


class Command(BaseCommand):
    help = "Idempotently backfill GRANT and CONSUME credit entries from existing enrollments."

    def handle(self, *args, **options):
        granted = 0
        consumed = 0
        for enrollment in Enrollment.objects.select_related("course").all():
            created = grant_for_enrollment(enrollment)
            granted += len(created)
            for lesson in Lesson.objects.filter(
                enrollment=enrollment,
                status=Lesson.Status.COMPLETED,
            ).exclude(kind=Lesson.Kind.TRIAL):
                if not CreditEntry.objects.filter(
                    lesson=lesson, kind=CreditEntry.Kind.CONSUME
                ).exists():
                    CreditEntry.objects.create(
                        enrollment=enrollment,
                        credit_type=CreditEntry.CreditType.LESSON,
                        kind=CreditEntry.Kind.CONSUME,
                        quantity=1,
                        lesson=lesson,
                        reason="Backfilled completed lesson",
                    )
                    consumed += 1
        self.stdout.write(
            self.style.SUCCESS(f"Backfilled {granted} grant(s) and {consumed} consume(s).")
        )
