from datetime import time, timedelta

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.crm.models import Activity, Contact, Enquiry, TrialWindow


class PublicEndpointsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.today = timezone.localdate()
        self.window = TrialWindow.objects.create(
            date=self.today + timedelta(days=1),
            start_time=time(7, 0),
            vehicle_type=TrialWindow.VehicleType.CAR,
            capacity=1,
            is_active=True,
        )

    def _base_payload(self, **overrides):
        data = {
            "name": "Priya Nair",
            "phone": "9876540001",
            "for_whom": "SELF",
            "consent": True,
            "consent_version": "v1",
            "website": "",
            "src": "google",
        }
        data.update(overrides)
        return data

    def test_enquiry_with_email_stores_it_and_sends_confirmation(self):
        from django.core import mail

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(
                "/api/crm/public/enquiry",
                self._base_payload(email="  Priya@Example.COM "),
                format="json",
            )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Contact.objects.get(phone="+919876540001").email, "priya@example.com")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["priya@example.com"])

    def test_enquiry_without_email_works_and_sends_nothing(self):
        from django.core import mail

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post("/api/crm/public/enquiry", self._base_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(Contact.objects.get(phone="+919876540001").email, "")

    def test_bad_email_is_rejected_and_existing_email_not_overwritten(self):
        bad = self.client.post(
            "/api/crm/public/enquiry", self._base_payload(email="not-an-email"), format="json"
        )
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)
        Contact.objects.create(phone="+919876540001", name="Priya", email="first@example.com")
        self.client.post(
            "/api/crm/public/enquiry", self._base_payload(email="other@example.com"), format="json"
        )
        self.assertEqual(Contact.objects.get(phone="+919876540001").email, "first@example.com")

    def test_public_creates_enquiry_and_consent(self):
        res = self.client.post("/api/crm/public/enquiry", self._base_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        contact = Contact.objects.get(phone="+919876540001")
        self.assertIsNotNone(contact.consent_at)
        self.assertEqual(contact.consent_version, "v1")
        self.assertEqual(Enquiry.objects.get(contact=contact).source, Enquiry.Source.GOOGLE)

    def test_public_requires_consent(self):
        res = self.client.post(
            "/api/crm/public/enquiry",
            self._base_payload(consent=False),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_honeypot_stores_nothing_but_201(self):
        res = self.client.post(
            "/api/crm/public/enquiry",
            self._base_payload(website="https://spam.example"),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Contact.objects.count(), 0)
        self.assertEqual(Enquiry.objects.count(), 0)

    def test_public_response_same_for_known_phone(self):
        r1 = self.client.post("/api/crm/public/enquiry", self._base_payload(), format="json")
        r2 = self.client.post(
            "/api/crm/public/enquiry",
            self._base_payload(name="Different Name"),
            format="json",
        )
        self.assertEqual(r1.status_code, r2.status_code)
        self.assertEqual(r1.json(), r2.json())

    def test_public_ip_rate_limit_6th_429(self):
        for i in range(5):
            res = self.client.post(
                "/api/crm/public/enquiry",
                self._base_payload(phone=f"987654010{i}"),
                format="json",
                REMOTE_ADDR="203.0.113.10",
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        r6 = self.client.post(
            "/api/crm/public/enquiry",
            self._base_payload(phone="9876540109"),
            format="json",
            REMOTE_ADDR="203.0.113.10",
        )
        self.assertEqual(r6.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_public_phone_daily_limit(self):
        for i in range(3):
            res = self.client.post(
                "/api/crm/public/enquiry",
                self._base_payload(phone="9876540200"),
                format="json",
                REMOTE_ADDR=f"203.0.113.2{i}",
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        r4 = self.client.post(
            "/api/crm/public/enquiry",
            self._base_payload(phone="9876540200"),
            format="json",
            REMOTE_ADDR="203.0.113.29",
        )
        self.assertEqual(r4.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_public_trial_full_409(self):
        target_date = (self.today + timedelta(days=1)).isoformat()
        r1 = self.client.post(
            "/api/crm/public/enquiry",
            self._base_payload(
                phone="9876540301",
                window_id=str(self.window.id),
                date=target_date,
            ),
            format="json",
            REMOTE_ADDR="203.0.113.31",
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        r2 = self.client.post(
            "/api/crm/public/enquiry",
            self._base_payload(
                phone="9876540302",
                window_id=str(self.window.id),
                date=target_date,
            ),
            format="json",
            REMOTE_ADDR="203.0.113.32",
        )
        self.assertEqual(r2.status_code, status.HTTP_409_CONFLICT)

    def test_public_endpoints_need_no_login_and_cannot_list_enquiries(self):
        slots = self.client.get("/api/crm/public/trial-slots?vehicle_type=CAR")
        self.assertEqual(slots.status_code, status.HTTP_200_OK)
        enquiries = self.client.get("/api/enquiries")
        self.assertEqual(enquiries.status_code, status.HTTP_403_FORBIDDEN)


    def test_public_enquiry_saves_query_notes_on_new_and_repeat_enquiry(self):
        r1 = self.client.post(
            "/api/crm/public/enquiry",
            {
                "name": "Query Tester",
                "phone": "9876540499",
                "notes": "Do you have weekend batches in Baner?",
                "consent": True,
            },
            format="json",
            REMOTE_ADDR="203.0.113.41",
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        enq = Enquiry.objects.get(contact__phone="+919876540499")
        self.assertEqual(enq.notes, "Do you have weekend batches in Baner?")
        self.assertTrue(
            enq.activities.filter(summary__icontains="weekend batches in Baner").exists()
        )

        # Repeat submission with `query` field appends to open enquiry notes
        r2 = self.client.post(
            "/api/crm/public/enquiry",
            {
                "name": "Query Tester",
                "phone": "9876540499",
                "query": "Also need automatic car",
                "consent": True,
            },
            format="json",
            REMOTE_ADDR="203.0.113.42",
        )
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)
        enq.refresh_from_db()
        self.assertIn("weekend batches in Baner", enq.notes)
        self.assertIn("Also need automatic car", enq.notes)
        self.assertTrue(
            enq.activities.filter(summary__icontains="Also need automatic car").exists()
        )
