from decouple import config
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import InstructorProfile, User
from apps.courses.models import Course

COURSES = [
    {
        "code": Course.Code.TWO_WHEELER,
        "name": "Two-Wheeler",
        "vehicle_type": Course.VehicleType.SCOOTER,
        "price_paise": 350000,
        "pricing": Course.Pricing.PER_COURSE,
        "lesson_count": 10,
        "lesson_minutes": 60,
        "simulator_sessions": 0,
        "includes_theory": True,
        "includes_home_pickup": False,
        "includes_licence_help": False,
        "extra_lesson_price_paise": 45000,
        "gst_rate_bp": 1800,
        "description": "Scooter training: 10 hours of riding plus a theory class.",
        "is_active": True,
    },
    {
        "code": Course.Code.CAR_LEARNER,
        "name": "Car Learner",
        "vehicle_type": Course.VehicleType.CAR,
        "price_paise": 750000,
        "pricing": Course.Pricing.PER_COURSE,
        "lesson_count": 20,
        "lesson_minutes": 60,
        "simulator_sessions": 4,
        "includes_theory": True,
        "includes_home_pickup": True,
        "includes_licence_help": False,
        "extra_lesson_price_paise": 45000,
        "gst_rate_bp": 1800,
        "description": "Car training: 20 hours of driving, home pickup, theory and 4 simulator sessions.",
        "is_active": True,
    },
    {
        "code": Course.Code.CAR_LICENCE,
        "name": "Car + Licence",
        "vehicle_type": Course.VehicleType.CAR,
        "price_paise": 1050000,
        "pricing": Course.Pricing.PER_COURSE,
        "lesson_count": 20,
        "lesson_minutes": 60,
        "simulator_sessions": 4,
        "includes_theory": True,
        "includes_home_pickup": True,
        "includes_licence_help": True,
        "extra_lesson_price_paise": 45000,
        "gst_rate_bp": 1800,
        "description": "Car Learner (20 hours) plus help with licence office (RTO) paperwork.",
        "is_active": True,
    },
    {
        "code": Course.Code.REFRESHER,
        "name": "Refresher",
        "vehicle_type": Course.VehicleType.CAR,
        "price_paise": 70000,
        "pricing": Course.Pricing.PER_LESSON,
        "lesson_count": None,
        "lesson_minutes": 60,
        "simulator_sessions": 0,
        "includes_theory": False,
        "includes_home_pickup": False,
        "includes_licence_help": False,
        "extra_lesson_price_paise": 45000,
        "gst_rate_bp": 1800,
        "description": "Pay-per-lesson 60-minute car refresher sessions.",
        "is_active": True,
    },
]

BASE_USERS = [
    {
        "username": "owner",
        "first_name": "Rajesh",
        "last_name": "Kulkarni",
        "email": "owner@firstgear.local",
        "phone": "+919000000001",
        "role": User.Role.OWNER,
        "gender": User.Gender.MALE,
        "is_staff": True,
        "is_superuser": True,
    },
    {
        "username": "staff1",
        "first_name": "Sneha",
        "last_name": "Joshi",
        "email": "staff1@firstgear.local",
        "phone": "+919000000002",
        "role": User.Role.STAFF,
        "gender": User.Gender.FEMALE,
        "is_staff": True,
        "is_superuser": False,
    },
    {
        "username": "staff2",
        "first_name": "Amit",
        "last_name": "Patil",
        "email": "staff2@firstgear.local",
        "phone": "+919000000003",
        "role": User.Role.STAFF,
        "gender": User.Gender.MALE,
        "is_staff": True,
        "is_superuser": False,
    },
    {
        "username": "mechanic1",
        "first_name": "Suresh",
        "last_name": "Shinde",
        "email": "mechanic1@firstgear.local",
        "phone": "+919000000004",
        "role": User.Role.MECHANIC,
        "gender": User.Gender.MALE,
        "is_staff": False,
        "is_superuser": False,
    },
]

INSTRUCTORS = [
    ("instructor1", "Priya", "Deshmukh", "+919000000011", User.Gender.FEMALE, InstructorProfile.Shift.MORNING, True, True, 40000),
    ("instructor2", "Neha", "Kamble", "+919000000012", User.Gender.FEMALE, InstructorProfile.Shift.EVENING, True, True, 40000),
    ("instructor3", "Anjali", "Gokhale", "+919000000013", User.Gender.FEMALE, InstructorProfile.Shift.BOTH, False, True, 35000),
    ("instructor4", "Kavita", "Bhosale", "+919000000014", User.Gender.FEMALE, InstructorProfile.Shift.MORNING, True, False, 38000),
    ("instructor5", "Vikram", "Pawar", "+919000000015", User.Gender.MALE, InstructorProfile.Shift.BOTH, True, True, 42000),
    ("instructor6", "Rohit", "Sawant", "+919000000016", User.Gender.MALE, InstructorProfile.Shift.MORNING, True, False, 38000),
    ("instructor7", "Siddharth", "Rane", "+919000000017", User.Gender.MALE, InstructorProfile.Shift.EVENING, True, True, 40000),
    ("instructor8", "Manoj", "Jadhav", "+919000000018", User.Gender.MALE, InstructorProfile.Shift.BOTH, True, False, 40000),
    ("instructor9", "Prakash", "More", "+919000000019", User.Gender.MALE, InstructorProfile.Shift.EVENING, False, True, 34000),
    ("instructor10", "Deepak", "Chavan", "+919000000020", User.Gender.MALE, InstructorProfile.Shift.MORNING, True, True, 40000),
]


class Command(BaseCommand):
    help = "Seed base courses, staff, owner, mechanic, and instructors (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        seed_password = config("SEED_PASSWORD", default="")
        if not seed_password:
            raise CommandError("SEED_PASSWORD environment variable is required.")

        for data in COURSES:
            Course.objects.update_or_create(
                code=data["code"],
                defaults={k: v for k, v in data.items() if k != "code"},
            )

        for data in BASE_USERS:
            user, _ = User.objects.update_or_create(
                username=data["username"],
                defaults={k: v for k, v in data.items() if k != "username"},
            )
            user.set_password(seed_password)
            user.save(update_fields=["password"])

        for (
            username,
            first_name,
            last_name,
            phone,
            gender,
            shift,
            teaches_car,
            teaches_scooter,
            hourly_rate_paise,
        ) in INSTRUCTORS:
            user, _ = User.objects.update_or_create(
                username=username,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": f"{username}@firstgear.local",
                    "phone": phone,
                    "role": User.Role.INSTRUCTOR,
                    "gender": gender,
                    "is_staff": False,
                    "is_superuser": False,
                },
            )
            user.set_password(seed_password)
            user.save(update_fields=["password"])

            InstructorProfile.objects.update_or_create(
                user=user,
                defaults={
                    "shift": shift,
                    "teaches_car": teaches_car,
                    "teaches_scooter": teaches_scooter,
                    "hourly_rate_paise": hourly_rate_paise,
                    "is_active": True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(COURSES)} courses, {len(BASE_USERS)} base users, "
                f"and {len(INSTRUCTORS)} instructors."
            )
        )
