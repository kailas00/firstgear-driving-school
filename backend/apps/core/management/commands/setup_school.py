"""First run for a real school: everything the app needs, and no sample people."""

from getpass import getpass

from decouple import config
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User
from apps.courses.models import Course

from .seed_base import COURSES


class Command(BaseCommand):
    help = "Set up a new school: starter courses, document vault, theory questions and the owner's login."

    def add_arguments(self, parser):
        parser.add_argument("--username", help="Login name for the owner")
        parser.add_argument("--phone", help="Owner's phone, for example +919812345678")

    def handle(self, *args, **options):
        call_command("createcachetable")
        call_command("vault_init")
        call_command("seed_questions")
        # Only on the first run, so prices the school has changed are never put back.
        if not Course.objects.exists():
            Course.objects.bulk_create(Course(**data) for data in COURSES)
            self.stdout.write(f"Added {len(COURSES)} starter courses. Change the prices under Courses.")

        if User.objects.filter(role=User.Role.OWNER).exists():
            self.stdout.write(self.style.SUCCESS("Ready. This school already has an owner login."))
            return
        username = options["username"] or input("Owner's login name: ").strip()
        phone = options["phone"] or input("Owner's phone (+91...): ").strip()
        password = config("OWNER_PASSWORD", default="") or getpass("Owner's password: ")
        user = User(username=username, phone=phone, role=User.Role.OWNER, is_staff=True, is_superuser=True)
        try:
            validate_password(password, user)
            user.set_password(password)
            user.full_clean()
        except ValidationError as exc:
            raise CommandError("\n".join(exc.messages)) from exc
        with transaction.atomic():
            user.save()
        self.stdout.write(self.style.SUCCESS(f"Ready. Log in as {username}, then add your cars and team."))
