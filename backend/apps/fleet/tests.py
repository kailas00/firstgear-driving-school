from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User

from .models import Vehicle


class FleetApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.instructor = User.objects.create_user(
            username="instructor_m2",
            password="TestPassword!123",
            email="instructor_m2@test.local",
            phone="+919922000001",
            role=User.Role.INSTRUCTOR,
        )
        self.mechanic = User.objects.create_user(
            username="mechanic_m2",
            password="TestPassword!123",
            email="mechanic_m2@test.local",
            phone="+919922000002",
            role=User.Role.MECHANIC,
        )
        self.staff = User.objects.create_user(
            username="staff_fleet_m2",
            password="TestPassword!123",
            email="staff_fleet_m2@test.local",
            phone="+919922000003",
            role=User.Role.STAFF,
        )
        self.vehicle = Vehicle.objects.create(
            name="Car 1",
            registration_number="MH12FG1001",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Maruti Suzuki Swift",
            is_dual_control=True,
            status=Vehicle.Status.AVAILABLE,
            odometer_km=15000,
        )

    def test_instructor_can_read_vehicles_but_gets_403_on_post(self):
        self.client.force_authenticate(user=self.instructor)
        get_res = self.client.get("/api/vehicles")
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        items = get_res.json()["results"]
        self.assertEqual(len(items), 1)
        self.assertEqual(
            set(items[0].keys()),
            {
                "id",
                "name",
                "registration_number",
                "vehicle_type",
                "make_model",
                "is_dual_control",
                "status",
                "odometer_km",
            },
        )

        post_res = self.client.post(
            "/api/vehicles",
            {
                "name": "Car 2",
                "registration_number": "MH12FG1002",
                "vehicle_type": Vehicle.VehicleType.CAR,
                "make_model": "Tata Tiago",
                "is_dual_control": True,
                "status": Vehicle.Status.AVAILABLE,
                "odometer_km": 10000,
            },
            format="json",
        )
        self.assertEqual(post_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_mechanic_can_read_vehicles_but_cannot_create(self):
        self.client.force_authenticate(user=self.mechanic)
        self.assertEqual(self.client.get("/api/vehicles").status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post("/api/vehicles", {}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_staff_can_create_vehicle(self):
        self.client.force_authenticate(user=self.staff)
        res = self.client.post(
            "/api/vehicles",
            {
                "name": "Scooter 1",
                "registration_number": "MH12FG2001",
                "vehicle_type": Vehicle.VehicleType.SCOOTER,
                "make_model": "Honda Activa 6G",
                "is_dual_control": False,
                "status": Vehicle.Status.AVAILABLE,
                "odometer_km": 4200,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.json()["name"], "Scooter 1")
