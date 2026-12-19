from unittest.mock import MagicMock, patch

import requests
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.serializers import member_id
from apps.learners.models import Learner
from apps.tracking.demo_live import SCHOOL, SPEED_KMH, demo_position, loop_seconds, plan_round


NO_NETWORK = patch("apps.tracking.demo_live.requests.get", side_effect=requests.ConnectionError)


@NO_NETWORK
class DemoLiveTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username="l1", password="x-pass-123", role=User.Role.LEARNER)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _pickup(self, name, area, lat, lng):
        user = User.objects.create_user(username=name, password="x-pass-123", role=User.Role.LEARNER)
        Learner.objects.create(user=user, pickup_address=f"{area}, Pune", pickup_lat=lat, pickup_lng=lng)

    def test_car_goes_round_all_pickups_and_back(self, _get):
        self._pickup("a", "Deccan Gymkhana", "18.5167", "73.8415")
        self._pickup("b", "Aundh", "18.5589", "73.8079")
        start = demo_position(0)
        loop = loop_seconds(start["round_km"])
        middle = demo_position(loop / 2)
        self.assertEqual(len(start["stops"]), 3)
        self.assertEqual(start["stops"][0]["name"], SCHOOL[0])
        self.assertNotEqual((start["lat"], start["lng"]), (middle["lat"], middle["lng"]))
        self.assertFalse(start["road_route"])  # no network in tests: straight-line fallback
        # One round later it is back where it started.
        self.assertAlmostEqual(demo_position(loop)["lat"], start["lat"], places=3)
        # Real city speed: in 2 seconds the car moves about 14 m, not hundreds.
        a, b = demo_position(100), demo_position(102)
        moved_km = ((a["lat"] - b["lat"]) ** 2 + (a["lng"] - b["lng"]) ** 2) ** 0.5 * 111
        self.assertLess(moved_km, 2 * SPEED_KMH / 3600 * 1.5)

    def test_only_area_centres_are_used_never_home_points(self, _get):
        # A learner's exact home point must not appear or be sent anywhere.
        self._pickup("secret_name", "12 Lane 4, Baner", "18.5612345", "73.7811111")
        self._pickup("odd", "<img src=x onerror=alert(1)>", "18.50", "73.80")
        stops = demo_position(0)["stops"]
        self.assertIn("Pickup · Baner", [s["name"] for s in stops])
        self.assertFalse(any("secret" in s["name"] or "<" in s["name"] for s in stops))
        self.assertFalse(any(abs(s["lat"] - 18.5612345) < 1e-6 for s in stops))

    def test_road_route_uses_the_trip_order_and_path(self, _get):
        stops = [SCHOOL, ("Pickup · A", 18.52, 73.84), ("Pickup · B", 18.55, 73.80)]
        fake = MagicMock(status_code=200)
        fake.json.return_value = {
            "code": "Ok",
            # OSRM says: visit B before A.
            "waypoints": [{"waypoint_index": 0}, {"waypoint_index": 2}, {"waypoint_index": 1}],
            "trips": [{"geometry": {"coordinates": [[73.8077, 18.5074], [73.80, 18.55], [73.84, 18.52], [73.8077, 18.5074]]}}],
        }
        with patch("apps.tracking.demo_live.requests.get", return_value=fake):
            plan = plan_round(stops)
        self.assertTrue(plan["road"])
        self.assertEqual([s[0] for s in plan["stops"]], [SCHOOL[0], "Pickup · B", "Pickup · A"])
        self.assertEqual(plan["path"][1], (18.55, 73.80))

    @override_settings(DEMO_MODE=True)
    def test_endpoint_on_in_demo_mode(self, _get):
        res = self.client.get("/api/tracking/demo/live")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["simulated"])
        self.assertNotIn("path", res.json())
        self.assertIn("path", self.client.get("/api/tracking/demo/live?full=1").json())

    @override_settings(DEMO_MODE=False)
    def test_endpoint_hidden_outside_demo_mode(self, _get):
        self.assertEqual(self.client.get("/api/tracking/demo/live").status_code, 404)

    def test_member_id_is_stable_and_shown_on_me(self, _get):
        self.client.force_authenticate(None)
        self.client.force_login(self.user)
        data = self.client.get("/api/auth/me").json()
        self.assertEqual(data["member_id"], member_id(self.user))
        self.assertTrue(data["member_id"].startswith("FG-LRN-"))
