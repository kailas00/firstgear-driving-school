import os
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.courses.models import Course
from apps.fleet.models import Vehicle
from apps.notifications.senders import notify_user
from apps.vault.models import VaultKey

KEY = "MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDE="


@override_settings(VAULT_MASTER_KEY=KEY)
class SetupSchoolTests(TestCase):
    def _run(self, password="Long-enough-81"):
        with patch.dict(os.environ, {"OWNER_PASSWORD": password}):
            call_command("setup_school", username="asha", phone="+919812345678", verbosity=0)

    def test_a_new_school_is_ready_and_has_no_sample_people(self):
        self._run()
        self.assertEqual(list(User.objects.values_list("username", "role")), [("asha", "OWNER")])
        self.assertTrue(VaultKey.objects.filter(is_active=True).exists())
        self.assertGreater(Course.objects.count(), 0)

    def test_running_it_again_keeps_the_schools_prices(self):
        self._run()
        Course.objects.update(price_paise=123400)
        self._run()
        self.assertFalse(Course.objects.exclude(price_paise=123400).exists())
        self.assertEqual(User.objects.count(), 1)

    def test_weak_password_is_refused(self):
        with self.assertRaises(CommandError):
            self._run("12345")
        self.assertFalse(User.objects.exists())

    def test_owner_adds_a_car_with_papers_and_changes_a_price(self):
        self._run()
        api = APIClient()
        api.force_authenticate(User.objects.get())
        car = api.post(
            "/api/vehicles",
            {"name": "Car A", "registration_number": "MH12AB1234", "vehicle_type": "CAR", "make_model": "Alto"},
            format="json",
        )
        self.assertEqual(car.status_code, 201)
        url = f"/api/vehicles/{car.json()['id']}/papers"
        self.assertEqual(api.post(url, {"doc_type": "INSURANCE", "valid_until": "soon"}, format="json").status_code, 400)
        for day in ("2030-01-01", "2031-01-01"):
            api.post(url, {"doc_type": "INSURANCE", "valid_until": day}, format="json")
        self.assertEqual(api.get("/api/vehicles").json()["results"][0]["papers"], {"INSURANCE": "2031-01-01"})
        self.assertEqual(Vehicle.objects.get().documents.count(), 1)
        course = Course.objects.first()
        res = api.patch(f"/api/courses/{course.id}", {"price_paise": 990000}, format="json")
        self.assertEqual((res.status_code, res.json()["price_paise"]), (200, 990000))

    @override_settings(SCHOOL_NAME="Sharma Motors")
    def test_messages_carry_the_schools_name(self):
        self._run()
        user = User.objects.get()
        notify_user(user, "FirstGear: Call FirstGear today.")
        self.assertEqual(user.notices.get().body, "Call Sharma Motors today.")
