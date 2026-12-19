from unittest import mock

from django.test import TestCase, override_settings

from apps.accounts.models import User


def _google_reply(status_code=200, **info):
    resp = mock.Mock(status_code=status_code)
    resp.json.return_value = info
    return resp


@override_settings(GOOGLE_CLIENT_ID="test-client.apps.googleusercontent.com")
class GoogleLoginTests(TestCase):
    url = "/api/auth/google/login"

    def post(self, reply):
        with mock.patch("requests.get", return_value=reply):
            return self.client.post(self.url, {"credential": "token"}, content_type="application/json")

    def test_new_google_user_becomes_learner_and_is_logged_in(self):
        res = self.post(
            _google_reply(
                aud="test-client.apps.googleusercontent.com",
                email="new.learner@gmail.com",
                email_verified="true",
                name="New Learner",
            )
        )
        self.assertEqual(res.status_code, 200)
        user = User.objects.get(email="new.learner@gmail.com")
        self.assertEqual(user.role, User.Role.LEARNER)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 200)

    def test_token_for_another_app_is_rejected(self):
        res = self.post(_google_reply(aud="someone-else", email="x@gmail.com", email_verified="true"))
        self.assertEqual(res.status_code, 400)
        self.assertFalse(User.objects.filter(email="x@gmail.com").exists())

    def test_unverified_email_is_rejected(self):
        res = self.post(
            _google_reply(aud="test-client.apps.googleusercontent.com", email="y@gmail.com", email_verified="false")
        )
        self.assertEqual(res.status_code, 400)

    def test_staff_cannot_use_google(self):
        User.objects.create(username="staffer", email="staff@gmail.com", role=User.Role.STAFF)
        res = self.post(
            _google_reply(aud="test-client.apps.googleusercontent.com", email="staff@gmail.com", email_verified="true")
        )
        self.assertEqual(res.status_code, 403)

    @override_settings(GOOGLE_CLIENT_ID="")
    def test_off_without_client_id(self):
        self.assertEqual(self.client.get("/api/auth/google").json()["enabled"], False)
        res = self.client.post(self.url, {"credential": "t"}, content_type="application/json")
        self.assertEqual(res.status_code, 503)
