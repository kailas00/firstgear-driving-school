from unittest.mock import patch

from django.test import SimpleTestCase, TestCase, override_settings

from apps.tracking.routes import compute_route_path, estimate_eta_with_method


class RouteHelperTests(SimpleTestCase):
    @patch("apps.tracking.routes.requests.get")
    def test_osrm_failure_falls_back_to_straight_line(self, mock_get):
        mock_get.side_effect = RuntimeError("timeout")
        stops = [(18.5074, 73.8077), (18.5167, 73.8412)]
        path = compute_route_path(stops)
        self.assertEqual(path, [[18.5074, 73.8077], [18.5167, 73.8412]])

    @override_settings(
        AVERAGE_SPEED_KMPH=25,
        CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    )
    @patch("apps.tracking.routes.requests.get")
    def test_eta_falls_back_to_haversine(self, mock_get):
        mock_get.side_effect = RuntimeError("network down")
        minutes, method = estimate_eta_with_method(18.5074, 73.8077, 18.5167, 73.8412)
        self.assertEqual(method, "haversine")
        self.assertGreaterEqual(minutes, 1)


class PickupPinTests(TestCase):
    def setUp(self):
        from apps.accounts.models import User
        from apps.learners.models import Learner
        from rest_framework.test import APIClient

        self.user = User.objects.create_user(
            username="pin_l", password="x-Strong-2026", role=User.Role.LEARNER, phone="+919000040001"
        )
        self.learner = Learner.objects.create(user=self.user)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_drop_pin_is_saved_and_used_for_routing(self):
        from apps.tracking.routes import resolve_pickup_coords

        res = self.client.patch(
            "/api/learners/me/pickup",
            {"mode": "HOME", "lat": 18.5590, "lng": 73.7868, "address": "Baner, Pune"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.learner.refresh_from_db()
        self.assertEqual(resolve_pickup_coords(self.learner), (18.559, 73.7868))
        got = self.client.get("/api/learners/me/pickup").json()
        self.assertEqual(got["pickup_address"], "Baner, Pune")

    def test_pin_outside_pune_is_refused(self):
        res = self.client.patch(
            "/api/learners/me/pickup", {"mode": "HOME", "lat": 28.6, "lng": 77.2}, format="json"
        )
        self.assertEqual(res.status_code, 400)

    def test_home_without_any_pin_is_refused(self):
        res = self.client.patch("/api/learners/me/pickup", {"mode": "HOME"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_garbage_coordinates_do_not_crash(self):
        res = self.client.patch(
            "/api/learners/me/pickup", {"mode": "HOME", "lat": "abc", "lng": "def"}, format="json"
        )
        self.assertEqual(res.status_code, 400)
