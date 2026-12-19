from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.serializers import member_id
from apps.tracking.demo_live import LOOP_SECONDS, demo_position


class DemoLiveTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="l1", password="x-pass-123", role=User.Role.LEARNER)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_car_moves_along_the_route_and_comes_back(self):
        start = demo_position(0)
        middle = demo_position(LOOP_SECONDS / 2)
        end = demo_position(LOOP_SECONDS)
        self.assertNotEqual((start["lat"], start["lng"]), (middle["lat"], middle["lng"]))
        self.assertEqual(end["eta_minutes"], 0)
        self.assertAlmostEqual(demo_position(2 * LOOP_SECONDS)["lat"], start["lat"], places=5)

    @override_settings(DEMO_MODE=True)
    def test_endpoint_on_in_demo_mode(self):
        res = self.client.get("/api/tracking/demo/live")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["simulated"])

    @override_settings(DEMO_MODE=False)
    def test_endpoint_hidden_outside_demo_mode(self):
        self.assertEqual(self.client.get("/api/tracking/demo/live").status_code, 404)

    def test_member_id_is_stable_and_shown_on_me(self):
        self.client.force_authenticate(None)
        self.client.force_login(self.user)
        data = self.client.get("/api/auth/me").json()
        self.assertEqual(data["member_id"], member_id(self.user))
        self.assertTrue(data["member_id"].startswith("FG-LRN-"))
