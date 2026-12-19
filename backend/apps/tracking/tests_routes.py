from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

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
