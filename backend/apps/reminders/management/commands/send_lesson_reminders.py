from django.core.management.base import BaseCommand

from apps.reminders.services import send_due_reminders


class Command(BaseCommand):
    help = "Send due H24 and H2 lesson reminders by email and in the app."

    def handle(self, *args, **options):
        result = send_due_reminders()
        self.stdout.write(
            self.style.SUCCESS(
                f"Reminders sent={result['sent']} skipped={result['skipped']} failed={result['failed']}"
            )
        )
