from unittest.mock import MagicMock, patch

import requests
from django.test import SimpleTestCase, TestCase, override_settings

from apps.notifications.senders import ConsoleSender, SendError, get_sender, send_quietly


class OpenWASenderTests(SimpleTestCase):
    @override_settings(
        WHATSAPP_PROVIDER="openwa",
        OPENWA_URL="http://wa.test",
        OPENWA_API_KEY="k",
        OPENWA_SESSION_ID="s1",
    )
    @patch("apps.notifications.senders.requests.post")
    def test_openwa_posts_text(self, mock_post):
        response = MagicMock(status_code=200)
        mock_post.return_value = response

        get_sender().send("+919876543210", "hi")

        mock_post.assert_called_once_with(
            "http://wa.test/api/sessions/s1/messages/send-text",
            headers={"X-API-Key": "k"},
            json={"chatId": "919876543210@c.us", "text": "hi"},
            timeout=10,
        )

    @override_settings(
        WHATSAPP_PROVIDER="openwa",
        OPENWA_URL="http://wa.test",
        OPENWA_API_KEY="k",
        OPENWA_SESSION_ID="s1",
    )
    @patch("apps.notifications.senders.requests.post")
    def test_openwa_non_2xx_raises(self, mock_post):
        mock_post.return_value = MagicMock(status_code=500, text="server error")
        with self.assertRaises(SendError):
            get_sender().send("+919876543210", "hi")

    @override_settings(
        WHATSAPP_PROVIDER="openwa",
        OPENWA_URL="http://wa.test",
        OPENWA_API_KEY="k",
        OPENWA_SESSION_ID="s1",
    )
    @patch("apps.notifications.senders.requests.post")
    def test_openwa_network_error_raises(self, mock_post):
        mock_post.side_effect = requests.ConnectionError("connection refused")
        with self.assertRaises(SendError):
            get_sender().send("+919876543210", "hi")

    @patch("apps.notifications.senders.get_sender")
    def test_send_quietly_swallows(self, mock_get_sender):
        mock_get_sender.return_value.send.side_effect = SendError("down")
        result = send_quietly("+919876543210", "hi")
        self.assertFalse(result)

    @override_settings(WHATSAPP_PROVIDER="console")
    def test_console_still_default(self):
        self.assertIsInstance(get_sender(), ConsoleSender)


class InAppNoticeTests(TestCase):
    def test_sent_message_lands_in_inbox_and_can_be_read(self):
        from rest_framework.test import APIClient

        from apps.accounts.models import User
        from apps.notifications.senders import send_quietly

        u = User.objects.create_user(username="nt1", password="x", role=User.Role.LEARNER, phone="+919988100001")
        other = User.objects.create_user(username="nt2", password="x", role=User.Role.LEARNER,
                                         phone="+919988100002")
        send_quietly("+919988100001", "FirstGear: Your lesson is now on 21 Dec, 10:00 AM.")
        c = APIClient()
        c.force_authenticate(user=u)
        data = c.get("/api/notices/me").json()
        self.assertEqual(data["unread"], 1)
        self.assertEqual(data["items"][0]["body"], "Your lesson is now on 21 Dec, 10:00 AM.")
        c.post("/api/notices/read")
        self.assertEqual(c.get("/api/notices/me").json()["unread"], 0)
        c.force_authenticate(user=other)
        self.assertEqual(c.get("/api/notices/me").json()["items"], [])
