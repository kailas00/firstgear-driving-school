from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.courses.models import Course


class AccountsAndAccessTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.password = "StrongTestPass!123"
        self.owner = User.objects.create_user(
            username="owner_test",
            password=self.password,
            email="owner@test.local",
            phone="+919900000001",
            role=User.Role.OWNER,
            first_name="Asha",
            last_name="Kulkarni",
        )
        self.learner = User.objects.create_user(
            username="learner_test",
            password=self.password,
            email="learner@test.local",
            phone="+919900000002",
            role=User.Role.LEARNER,
            first_name="Rohan",
            last_name="Desai",
        )

    def test_health_works_logged_out(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json(), {"status": "ok", "db": "ok"})

    def test_me_requires_login(self):
        res = self.client.get("/api/auth/me")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_login_succeeds_with_right_password(self):
        res = self.client.post(
            "/api/auth/login",
            {"username": self.owner.username, "password": self.password},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()
        self.assertEqual(data["username"], self.owner.username)
        self.assertEqual(data["role"], User.Role.OWNER)
        self.assertEqual(data["phone"], self.owner.phone)
        self.assertNotIn("password", data)

    def test_login_fails_with_wrong_password_generic_message(self):
        res_wrong_pw = self.client.post(
            "/api/auth/login",
            {"username": self.owner.username, "password": "wrong-password"},
            format="json",
        )
        res_wrong_user = self.client.post(
            "/api/auth/login",
            {"username": "nonexistent_user", "password": "wrong-password"},
            format="json",
        )
        self.assertEqual(res_wrong_pw.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            res_wrong_pw.json(),
            {"detail": "Invalid username or password"},
        )
        self.assertEqual(res_wrong_user.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res_wrong_pw.json(), res_wrong_user.json())

    def test_learner_forbidden_to_create_course(self):
        self.client.force_authenticate(user=self.learner)
        res = self.client.post(
            "/api/courses",
            {
                "code": Course.Code.TWO_WHEELER,
                "name": "Two-Wheeler",
                "vehicle_type": Course.VehicleType.SCOOTER,
                "price_paise": 350000,
                "pricing": Course.Pricing.PER_COURSE,
                "lesson_count": 10,
                "lesson_minutes": 30,
                "extra_lesson_price_paise": 45000,
                "is_active": True,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_create_course(self):
        self.client.force_authenticate(user=self.owner)
        res = self.client.post(
            "/api/courses",
            {
                "code": Course.Code.TWO_WHEELER,
                "name": "Two-Wheeler",
                "vehicle_type": Course.VehicleType.SCOOTER,
                "price_paise": 350000,
                "pricing": Course.Pricing.PER_COURSE,
                "lesson_count": 10,
                "lesson_minutes": 30,
                "extra_lesson_price_paise": 45000,
                "is_active": True,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        data = res.json()
        self.assertEqual(data["code"], Course.Code.TWO_WHEELER)
        self.assertEqual(
            set(data.keys()),
            {
                "id",
                "code",
                "name",
                "vehicle_type",
                "price_paise",
                "pricing",
                "lesson_count",
                "lesson_minutes",
                "extra_lesson_price_paise",
                "is_active",
            },
        )


class RegisterTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_creates_learner_without_phone_and_logs_in(self):
        res = self.client.post(
            "/api/auth/register",
            {
                "full_name": "Riya Sharma",
                "username": "riya_sharma",
                "email": "riya@example.com",
                "password": "Password123!",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.content)
        data = res.json()
        self.assertEqual(data["username"], "riya_sharma")
        self.assertEqual(data["role"], User.Role.LEARNER)

        me = self.client.get("/api/auth/me")
        self.assertEqual(me.status_code, status.HTTP_200_OK)

        # Duplicate username returns 400
        dup = self.client.post(
            "/api/auth/register",
            {
                "full_name": "Riya Two",
                "username": "riya_sharma",
                "password": "Password123!",
            },
            format="json",
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)


class InstructorVehicleAssignmentTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(
            username="inst_assign_staff",
            password="x",
            role=User.Role.STAFF,
            phone="+919988100001",
        )
        self.inst_user = User.objects.create_user(
            username="inst_assign_f",
            password="x",
            role=User.Role.INSTRUCTOR,
            gender=User.Gender.FEMALE,
            phone="+919988100002",
        )
        from apps.accounts.models import InstructorProfile
        from apps.fleet.models import Vehicle

        self.profile = InstructorProfile.objects.create(
            user=self.inst_user, teaches_car=True
        )
        self.vehicle = Vehicle.objects.create(
            name="Swift Female",
            registration_number="MH12FA0001",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Maruti Swift",
            is_dual_control=True,
            odometer_km=5000,
        )

    def test_staff_can_assign_and_clear_instructor_vehicle(self):
        self.client.force_authenticate(user=self.staff)
        res = self.client.patch(
            f"/api/instructors/{self.profile.id}",
            {"assigned_vehicle": str(self.vehicle.id)},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK, res.content)
        self.assertEqual(res.json()["assigned_vehicle"], str(self.vehicle.id))
        self.assertEqual(res.json()["assigned_vehicle_name"], "Swift Female")

        clr = self.client.patch(
            f"/api/instructors/{self.profile.id}",
            {"assigned_vehicle": None},
            format="json",
        )
        self.assertEqual(clr.status_code, status.HTTP_200_OK, clr.content)
        self.assertIsNone(clr.json()["assigned_vehicle"])
