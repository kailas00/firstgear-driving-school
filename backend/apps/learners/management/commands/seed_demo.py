from datetime import date, timedelta

from decouple import config
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.courses.models import Course
from apps.fleet.models import Vehicle
from apps.learners.models import Enquiry, Learner, ParentLink
from apps.licensing.models import LicenceRecord, MockQuestion

CAR_MODELS = [
    "Maruti Suzuki Alto K10",
    "Maruti Suzuki Swift",
    "Hyundai Grand i10 Nios",
    "Tata Tiago",
    "Maruti Suzuki Wagon R",
    "Hyundai i20",
]

SCOOTER_MODELS = [
    "Honda Activa 6G",
    "TVS Jupiter 125",
    "Suzuki Access 125",
]

LEARNERS = [
    {
        "username": "learner1",
        "first_name": "Aarav",
        "last_name": "Desai",
        "phone": "+919000000101",
        "gender": User.Gender.MALE,
        "dob": date(2004, 3, 14),
        "address": "12 Prabhat Road, Deccan Gymkhana, Pune",
        "pickup_address": "Deccan Gymkhana Bus Stop, Pune",
        "pickup_lat": "18.516726",
        "pickup_lng": "73.841529",
        "prefers_female_instructor": False,
        "stage": LicenceRecord.Stage.DOCS_PENDING,
        "ll_number": "",
        "ll_days_ago": None,
        "test_days_ahead": None,
    },
    {
        "username": "learner2",
        "first_name": "Diya",
        "last_name": "Kulkarni",
        "phone": "+919000000102",
        "gender": User.Gender.FEMALE,
        "dob": date(2005, 7, 22),
        "address": "404 Baner Road, Near Balewadi High Street, Pune",
        "pickup_address": "Balewadi High Street Gate, Pune",
        "pickup_lat": "18.572496",
        "pickup_lng": "73.773156",
        "prefers_female_instructor": True,
        "stage": LicenceRecord.Stage.DOCS_COLLECTED,
        "ll_number": "",
        "ll_days_ago": None,
        "test_days_ahead": None,
    },
    {
        "username": "learner3",
        "first_name": "Rohan",
        "last_name": "Patil",
        "phone": "+919000000103",
        "gender": User.Gender.MALE,
        "dob": date(2001, 11, 5),
        "address": "22 Kothrud Depot Lane, Pune",
        "pickup_address": "Kothrud Depot Metro Station, Pune",
        "pickup_lat": "18.507351",
        "pickup_lng": "73.807654",
        "prefers_female_instructor": False,
        "stage": LicenceRecord.Stage.LL_APPLIED,
        "ll_number": "",
        "ll_days_ago": None,
        "test_days_ahead": None,
    },
    {
        "username": "learner4",
        "first_name": "Ananya",
        "last_name": "Joshi",
        "phone": "+919000000104",
        "gender": User.Gender.FEMALE,
        "dob": date(2003, 1, 19),
        "address": "78 Viman Nagar, Near Phoenix Mall, Pune",
        "pickup_address": "Viman Nagar Chowk, Pune",
        "pickup_lat": "18.567914",
        "pickup_lng": "73.914343",
        "prefers_female_instructor": True,
        "stage": LicenceRecord.Stage.LL_ISSUED,
        "ll_number": "MH12/LL/2026/00104",
        "ll_days_ago": 45,
        "test_days_ahead": None,
    },
    {
        "username": "learner5",
        "first_name": "Siddhant",
        "last_name": "Bhosale",
        "phone": "+919000000105",
        "gender": User.Gender.MALE,
        "dob": date(2002, 9, 30),
        "address": "9 Hadapsar Gadital, Solapur Road, Pune",
        "pickup_address": "Magarpatta Main Gate, Hadapsar, Pune",
        "pickup_lat": "18.515806",
        "pickup_lng": "73.927164",
        "prefers_female_instructor": False,
        "stage": LicenceRecord.Stage.TEST_BOOKED,
        "ll_number": "MH12/LL/2026/00105",
        "ll_days_ago": 60,
        "test_days_ahead": 10,
    },
]

PARENTS = [
    ("parent1", "Meera", "Desai", "+919000000111", User.Gender.FEMALE, "learner1"),
    ("parent2", "Sunil", "Kulkarni", "+919000000112", User.Gender.MALE, "learner2"),
]

ENQUIRIES = [
    {
        "name": "Tanvi Gokhale",
        "phone": "+919000000121",
        "source": Enquiry.Source.WHATSAPP,
        "course_code": Course.Code.CAR_LICENCE,
        "has_learner_licence": False,
        "preferred_time": "Morning 7-9 AM",
        "pickup_address": "Aundh, Near Parihar Chowk, Pune",
        "status": Enquiry.Status.NEW,
        "notes": "Asked about female instructor availability.",
    },
    {
        "name": "Omkar Shinde",
        "phone": "+919000000122",
        "source": Enquiry.Source.CALL,
        "course_code": Course.Code.CAR_LEARNER,
        "has_learner_licence": True,
        "preferred_time": "Evening 5-7 PM",
        "pickup_address": "Wakad, Near Datta Mandir Road, Pune",
        "status": Enquiry.Status.CONTACTED,
        "notes": "Callback scheduled for weekend.",
    },
    {
        "name": "Isha Pawar",
        "phone": "+919000000123",
        "source": Enquiry.Source.WALK_IN,
        "course_code": Course.Code.TWO_WHEELER,
        "has_learner_licence": False,
        "preferred_time": "Morning 9-10 AM",
        "pickup_address": "Shivajinagar, FC Road, Pune",
        "status": Enquiry.Status.TRIAL_BOOKED,
        "notes": "Prefers scooter training before college.",
    },
    {
        "name": "Karan Mehta",
        "phone": "+919000000124",
        "source": Enquiry.Source.WEBSITE,
        "course_code": Course.Code.REFRESHER,
        "has_learner_licence": True,
        "preferred_time": "Weekend afternoons",
        "pickup_address": "Koregaon Park, Lane 7, Pune",
        "status": Enquiry.Status.ENROLLED,
        "notes": "Already holds DL, wants highway confidence.",
    },
    {
        "name": "Nikhil More",
        "phone": "+919000000125",
        "source": Enquiry.Source.CALL,
        "course_code": Course.Code.CAR_LICENCE,
        "has_learner_licence": False,
        "preferred_time": "Evening 6-8 PM",
        "pickup_address": "Pimpri, Near Finolex Chowk, Pune",
        "status": Enquiry.Status.LOST,
        "notes": "Relocated out of Pune.",
    },
]

MOCK_QUESTIONS = [
    {
        "category": MockQuestion.Category.SIGNS,
        "text": "What does an octagonal red road sign indicate?",
        "options": ["Stop", "Give Way", "No Entry", "Speed Limit"],
        "correct_index": 0,
    },
    {
        "category": MockQuestion.Category.SIGNS,
        "text": "What is the shape of mandatory road signs in India?",
        "options": ["Triangle", "Circle", "Rectangle", "Diamond"],
        "correct_index": 1,
    },
    {
        "category": MockQuestion.Category.SIGNS,
        "text": "What does a triangular sign with a red border indicate?",
        "options": ["Information", "Mandatory instruction", "Cautionary warning", "Parking zone"],
        "correct_index": 2,
    },
    {
        "category": MockQuestion.Category.SIGNS,
        "text": "What does a blue rectangular sign with a white 'P' mean?",
        "options": ["Pedestrian crossing", "Parking allowed", "Police station ahead", "Petrol pump"],
        "correct_index": 1,
    },
    {
        "category": MockQuestion.Category.RULES,
        "text": "On a two-lane road in India, which side should you normally overtake from?",
        "options": ["Left side", "Right side", "Either side", "Shoulder"],
        "correct_index": 1,
    },
    {
        "category": MockQuestion.Category.RULES,
        "text": "What is the legal minimum age in India to obtain a licence for a geared motor car?",
        "options": ["16 years", "17 years", "18 years", "21 years"],
        "correct_index": 2,
    },
    {
        "category": MockQuestion.Category.RULES,
        "text": "How long is a Learner's Licence valid in India?",
        "options": ["3 months", "6 months", "1 year", "5 years"],
        "correct_index": 1,
    },
    {
        "category": MockQuestion.Category.RULES,
        "text": "When approaching an unmanned railway level crossing, a driver must:",
        "options": [
            "Speed up and cross quickly",
            "Honk continuously and drive across",
            "Stop, look both ways, and proceed only when safe",
            "Follow the vehicle in front without stopping",
        ],
        "correct_index": 2,
    },
    {
        "category": MockQuestion.Category.SAFETY,
        "text": "When driving behind another vehicle, what should you maintain?",
        "options": [
            "Less than 1 metre gap",
            "A safe braking distance",
            "High beam headlights",
            "Continuous horn",
        ],
        "correct_index": 1,
    },
    {
        "category": MockQuestion.Category.SAFETY,
        "text": "Which vehicles always have priority on Indian roads?",
        "options": [
            "Private taxis",
            "Heavy trucks",
            "Ambulances and fire service vehicles",
            "Two-wheelers",
        ],
        "correct_index": 2,
    },
]


class Command(BaseCommand):
    help = "Seed demo fleet, learners, parents, enquiries, and mock questions (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        seed_password = config("SEED_PASSWORD", default="")
        if not seed_password:
            raise CommandError("SEED_PASSWORD environment variable is required.")

        call_command("seed_base")

        # 12 dual-control cars
        for i in range(1, 13):
            Vehicle.objects.update_or_create(
                name=f"Car {i}",
                defaults={
                    "registration_number": f"MH12FG{1000 + i}",
                    "vehicle_type": Vehicle.VehicleType.CAR,
                    "make_model": CAR_MODELS[(i - 1) % len(CAR_MODELS)],
                    "is_dual_control": True,
                    "status": Vehicle.Status.AVAILABLE,
                    "odometer_km": 12000 + (i * 1500),
                },
            )

        # 6 scooters
        for i in range(1, 7):
            Vehicle.objects.update_or_create(
                name=f"Scooter {i}",
                defaults={
                    "registration_number": f"MH12FG{2000 + i}",
                    "vehicle_type": Vehicle.VehicleType.SCOOTER,
                    "make_model": SCOOTER_MODELS[(i - 1) % len(SCOOTER_MODELS)],
                    "is_dual_control": False,
                    "status": Vehicle.Status.AVAILABLE,
                    "odometer_km": 4000 + (i * 800),
                },
            )

        today = timezone.localdate()
        learner_map = {}

        for data in LEARNERS:
            user, _ = User.objects.update_or_create(
                username=data["username"],
                defaults={
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                    "email": f"{data['username']}@firstgear.local",
                    "phone": data["phone"],
                    "role": User.Role.LEARNER,
                    "gender": data["gender"],
                    "is_staff": False,
                    "is_superuser": False,
                },
            )
            user.set_password(seed_password)
            user.save(update_fields=["password"])

            learner, _ = Learner.objects.update_or_create(
                user=user,
                defaults={
                    "date_of_birth": data["dob"],
                    "address": data["address"],
                    "pickup_address": data["pickup_address"],
                    "pickup_lat": data["pickup_lat"],
                    "pickup_lng": data["pickup_lng"],
                    "prefers_female_instructor": data["prefers_female_instructor"],
                },
            )
            learner_map[data["username"]] = learner

            ll_issued_on = (
                today - timedelta(days=data["ll_days_ago"])
                if data["ll_days_ago"] is not None
                else None
            )
            ll_expires_on = (
                ll_issued_on + timedelta(days=180)
                if ll_issued_on is not None
                else None
            )
            dl_test_date = (
                today + timedelta(days=data["test_days_ahead"])
                if data["test_days_ahead"] is not None
                else None
            )

            LicenceRecord.objects.update_or_create(
                learner=learner,
                defaults={
                    "stage": data["stage"],
                    "ll_number": data["ll_number"],
                    "ll_issued_on": ll_issued_on,
                    "ll_expires_on": ll_expires_on,
                    "dl_test_date": dl_test_date,
                },
            )

        for username, first_name, last_name, phone, gender, learner_username in PARENTS:
            parent_user, _ = User.objects.update_or_create(
                username=username,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": f"{username}@firstgear.local",
                    "phone": phone,
                    "role": User.Role.PARENT,
                    "gender": gender,
                    "is_staff": False,
                    "is_superuser": False,
                },
            )
            parent_user.set_password(seed_password)
            parent_user.save(update_fields=["password"])

            ParentLink.objects.get_or_create(
                parent=parent_user,
                learner=learner_map[learner_username],
            )

        courses_by_code = {c.code: c for c in Course.objects.all()}
        staff_user = User.objects.filter(role=User.Role.STAFF).order_by("username").first()

        for data in ENQUIRIES:
            Enquiry.objects.update_or_create(
                phone=data["phone"],
                defaults={
                    "name": data["name"],
                    "source": data["source"],
                    "course_interest": courses_by_code.get(data["course_code"]),
                    "has_learner_licence": data["has_learner_licence"],
                    "preferred_time": data["preferred_time"],
                    "pickup_address": data["pickup_address"],
                    "status": data["status"],
                    "assigned_to": staff_user,
                    "notes": data["notes"],
                },
            )

        for q in MOCK_QUESTIONS:
            MockQuestion.objects.update_or_create(
                text=q["text"],
                defaults={
                    "options": q["options"],
                    "correct_index": q["correct_index"],
                    "category": q["category"],
                    "is_active": True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Seeded 12 cars, 6 scooters, 5 learners with licence records, "
                "2 parents with links, 5 enquiries, and 10 mock questions."
            )
        )
