from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User

URL = "/api/tracking/road-route"
PTS = "18.5204,73.8567;18.5300,73.8700"
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


def ok():
    r = MagicMock()
    r.status_code = 200
    r.json.return_value = {
        "routes": [{"distance": 1500.4, "duration": 300.2, "geometry": {"coordinates": [[73.8567, 18.5204], [73.86, 18.525], [73.87, 18.53]]}}]
    }
    return r


def bad():
    r = MagicMock()
    r.status_code = 500
    return r


@override_settings(CACHES=CACHES)
class RoadRouteTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="rr_i", password="x-Strong-2026", role=User.Role.INSTRUCTOR, phone="+919000050001"
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    @patch("apps.tracking.routes.requests.get")
    def test_success_and_cache(self, get):
        get.return_value = ok()
        res = self.client.get(URL, {"points": PTS})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["source"], "road")
        self.assertEqual(res.data["distance_m"], 1500)
        self.assertEqual(res.data["path"][0], [18.5204, 73.8567])
        calls = get.call_count
        self.client.get(URL, {"points": PTS})
        self.assertEqual(get.call_count, calls)

    @patch("apps.tracking.routes.requests.get")
    def test_first_server_fails_second_used(self, get):
        get.side_effect = [RuntimeError("x"), RuntimeError("y"), ok()]
        res = self.client.get(URL, {"points": PTS})
        self.assertEqual(res.data["source"], "road")
        self.assertIn("routing.openstreetmap.de", get.call_args[0][0])

    @patch("apps.tracking.routes.requests.get")
    def test_both_fail_straight(self, get):
        get.side_effect = RuntimeError("down")
        res = self.client.get(URL, {"points": PTS})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["source"], "straight")
        self.assertEqual(res.data["straight_legs"], 1)
        self.assertEqual(len(res.data["path"]), 2)

    @patch("apps.tracking.routes.requests.get")
    def test_only_failing_leg_is_straight(self, get):
        # whole-trip: 3 failures (osrm x2, de x1); leg1 ok; leg2 fails on all 3 tries
        get.side_effect = [bad(), bad(), bad(), ok(), bad(), bad(), bad()]
        res = self.client.get(URL + "?points=18.52,73.85;18.53,73.87;18.54,73.88")
        self.assertEqual(res.data["source"], "straight")
        self.assertEqual(res.data["straight_legs"], 1)

    def test_bad_input(self):
        for q in ["", "abc", "18.5,73.8", "18.5,73.8;nan,73.8", "18.5,73.8;40.0,10.0", ";".join(["18.5,73.8"] * 26)]:
            self.assertEqual(self.client.get(URL, {"points": q}).status_code, 400, q)

    def test_unauthenticated(self):
        res = APIClient().get(URL, {"points": PTS})
        self.assertIn(res.status_code, (401, 403))
