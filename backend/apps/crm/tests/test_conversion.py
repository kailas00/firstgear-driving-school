from datetime import date, time

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import InstructorProfile, User
from apps.crm.conversion import ConversionError, convert
from apps.crm.intake import intake
from apps.crm.models import Enquiry, TrialWindow
from apps.crm.pipeline import change_status
from apps.crm.trials import confirm, request_trial
from apps.fleet.models import Vehicle
from apps.learners.models import ParentLink


class ConversionTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.staff = User.objects.create_user(
            username="staff_cv",
            password="TestPassword!123",
            email="staff_cv@test.local",
            phone="+919966000001",
            role=User.Role.STAFF,
        )
        self.instructor = User.objects.create_user(
            username="inst_cv",
            password="TestPassword!123",
            email="inst_cv@test.local",
            phone="+919966000002",
            role=User.Role.INSTRUCTOR,
        )
        InstructorProfile.objects.create(user=self.instructor, teaches_car=True)
        self.car = Vehicle.objects.create(
            name="Car CV",
            registration_number="MH12CV0001",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Swift",
            is_dual_control=True,
        )
        self.window = TrialWindow.objects.create(
            date=self.today,
            start_time=time(14, 0),
            vehicle_type=TrialWindow.VehicleType.CAR,
            capacity=2,
        )

    def test_convert_self(self):
        e, _ = intake(
            phone="9876530001",
            name="Kiran Deshmukh",
            source=Enquiry.Source.CALL,
            pickup_address="Baner, Pune",
            tags=[Enquiry.Tag.FEMALE_INSTRUCTOR],
        )
        change_status(e, Enquiry.Status.CONTACTED, actor=self.staff)
        learner = convert(e, actor=self.staff)

        self.assertEqual(learner.user.role, User.Role.LEARNER)
        self.assertEqual(learner.user.phone, "+919876530001")
        self.assertFalse(learner.user.has_usable_password())
        self.assertEqual(learner.pickup_address, "Baner, Pune")
        self.assertTrue(learner.prefers_female_instructor)
        e.refresh_from_db()
        self.assertEqual(e.status, Enquiry.Status.ENROLLED)
        self.assertEqual(e.converted_learner_id, learner.id)

    def test_convert_child_creates_parent_link(self):
        e, _ = intake(
            phone="9876530002",
            name="Meera Parent",
            source=Enquiry.Source.WHATSAPP,
            for_whom=Enquiry.ForWhom.CHILD,
            learner_name="Aarav Child",
            learner_date_of_birth=date(2008, 5, 10),
        )
        change_status(e, Enquiry.Status.CONTACTED, actor=self.staff)
        learner = convert(e, actor=self.staff)

        self.assertIsNone(learner.user.phone)
        self.assertEqual(learner.user.first_name, "Aarav")
        link = ParentLink.objects.get(learner=learner)
        self.assertEqual(link.parent.role, User.Role.PARENT)
        self.assertEqual(link.parent.phone, "+919876530002")

    def test_second_child_reuses_parent(self):
        e1, _ = intake(
            phone="9876530003",
            name="Sunil Kulkarni",
            source=Enquiry.Source.CALL,
            for_whom=Enquiry.ForWhom.CHILD,
            learner_name="Child One",
        )
        change_status(e1, Enquiry.Status.CONTACTED, actor=self.staff)
        l1 = convert(e1, actor=self.staff)

        e2, _ = intake(
            phone="9876530003",
            name="Sunil Kulkarni",
            source=Enquiry.Source.CALL,
            for_whom=Enquiry.ForWhom.CHILD,
            learner_name="Child Two",
        )
        change_status(e2, Enquiry.Status.CONTACTED, actor=self.staff)
        l2 = convert(e2, actor=self.staff)

        p1 = ParentLink.objects.get(learner=l1).parent
        p2 = ParentLink.objects.get(learner=l2).parent
        self.assertEqual(p1.id, p2.id)

    def test_convert_moves_trial_lesson(self):
        e, _ = intake(phone="9876530004", name="Trial Move", source=Enquiry.Source.WEBSITE)
        req = request_trial(e, self.window, self.today, actor=self.staff, today=self.today)
        lesson = confirm(req, instructor=self.instructor, vehicle=self.car, actor=self.staff)

        learner = convert(e, actor=self.staff)
        lesson.refresh_from_db()
        self.assertIsNone(lesson.enquiry_id)
        self.assertEqual(lesson.learner_id, learner.id)

    def test_convert_twice_fails(self):
        e, _ = intake(phone="9876530005", name="Twice Lead", source=Enquiry.Source.CALL)
        change_status(e, Enquiry.Status.CONTACTED, actor=self.staff)
        convert(e, actor=self.staff)
        with self.assertRaises(ConversionError):
            convert(e, actor=self.staff)

    def test_phone_used_by_staff_user_fails(self):
        e, _ = intake(
            phone=self.staff.phone,
            name="Staff Clash",
            source=Enquiry.Source.CALL,
        )
        change_status(e, Enquiry.Status.CONTACTED, actor=self.staff)
        with self.assertRaises(ConversionError):
            convert(e, actor=self.staff)
