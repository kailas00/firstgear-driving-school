from unittest.mock import MagicMock, patch

import requests
from django.test import SimpleTestCase, override_settings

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
