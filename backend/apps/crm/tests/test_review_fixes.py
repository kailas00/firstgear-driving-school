from datetime import date, datetime, time, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.net import client_ip
from apps.courses.models import Course
from apps.crm.conversion import ConversionError, convert
from apps.crm.intake import intake
from apps.crm.models import Activity, Contact, Enquiry, FollowUp, TrialRequest, TrialWindow
from apps.crm.pipeline import change_status, log_activity
from apps.crm.trials import InvalidAssignment, book_by_staff, confirm, mark_done, request_trial
from apps.crm.workhours import is_overdue
from apps.fleet.models import Vehicle
from apps.lessons.models import Lesson

IST = ZoneInfo("Asia/Kolkata")


def make_user(name, role, n):
    return User.objects.create_user(
        username=name,
        password="TestPassword!123",
        email=f"{name}@test.local",
        phone=f"+91995500{n:04d}",
        role=role,
    )


def make_course(code="CAR_LEARNER", vehicle="CAR"):
    return Course.objects.create(
        code=code,
        name=code.title(),
        vehicle_type=vehicle,
        price_paise=750000,
        pricing=Course.Pricing.PER_COURSE,
        lesson_count=10,
        lesson_minutes=45,
        extra_lesson_price_paise=70000,
    )


class ClientIpTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_helper_ignores_header_by_default(self):
        req = RequestFactory().get("/", HTTP_X_FORWARDED_FOR="1.1.1.1, 2.2.2.2", REMOTE_ADDR="9.9.9.9")
        self.assertEqual(client_ip(req), "9.9.9.9")

    @override_settings(CRM_TRUSTED_PROXY_COUNT=1)
    def test_helper_takes_entry_added_by_our_proxy(self):
        # Client forged "1.1.1.1"; our single proxy appended the real address 2.2.2.2.
        req = RequestFactory().get("/", HTTP_X_FORWARDED_FOR=" 1.1.1.1 , 2.2.2.2", REMOTE_ADDR="9.9.9.9")
        self.assertEqual(client_ip(req), "2.2.2.2")

    @override_settings(CRM_TRUSTED_PROXY_COUNT=2)
    def test_helper_with_two_proxies(self):
        req = RequestFactory().get("/", HTTP_X_FORWARDED_FOR="6.6.6.6, 3.3.3.3, 10.0.0.5", REMOTE_ADDR="9.9.9.9")
        self.assertEqual(client_ip(req), "3.3.3.3")

    @override_settings(CRM_TRUSTED_PROXY_COUNT=1)
    def test_helper_rejects_garbage_and_short_headers(self):
        bad = RequestFactory().get("/", HTTP_X_FORWARDED_FOR="not-an-ip", REMOTE_ADDR="9.9.9.9")
        self.assertEqual(client_ip(bad), "9.9.9.9")
        missing = RequestFactory().get("/", REMOTE_ADDR="9.9.9.9")
        self.assertEqual(client_ip(missing), "9.9.9.9")

    @override_settings(CRM_TRUSTED_PROXY_COUNT=1)
    def test_forged_left_entries_share_one_bucket(self):
        # Changing the forged leftmost value must not create new rate-limit buckets.
        for i in range(5):
            r = self.client.post(
                "/api/crm/public/enquiry",
                {"name": "A", "phone": f"98765403{i:02d}", "consent": True},
                format="json",
                REMOTE_ADDR="10.0.0.1",
                HTTP_X_FORWARDED_FOR=f"198.51.100.{i}, 203.0.113.9",
            )
            self.assertEqual(r.status_code, 201)
        r = self.client.post(
            "/api/crm/public/enquiry",
            {"name": "A", "phone": "9876540399", "consent": True},
            format="json",
            REMOTE_ADDR="10.0.0.1",
            HTTP_X_FORWARDED_FOR="198.51.100.77, 203.0.113.9",
        )
        self.assertEqual(r.status_code, 429)

    @override_settings(CRM_TRUSTED_PROXY_COUNT=1)
    def test_rate_limit_buckets_per_forwarded_ip(self):
        def post(i, xff):
            return self.client.post(
                "/api/crm/public/enquiry",
                {"name": "A", "phone": f"98765402{i:02d}", "consent": True},
                format="json",
                REMOTE_ADDR="10.0.0.1",
                HTTP_X_FORWARDED_FOR=xff,
            )

        for i in range(5):
            self.assertEqual(post(i, "203.0.113.1").status_code, 201)
        self.assertEqual(post(5, "203.0.113.1").status_code, 429)
        for i in range(10, 15):
            self.assertEqual(post(i, "203.0.113.2").status_code, 201)


class WaitingOverdueTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.staff = make_user("staff_rf1", User.Role.STAFF, 1)
        self.today = timezone.localdate()
        self.window = TrialWindow.objects.create(
            date=self.today + timedelta(days=1),
            start_time=time(7, 0),
            vehicle_type="CAR",
            capacity=2,
        )

    def test_public_trial_request_stays_waiting_and_overdue_until_human_contact(self):
        res = APIClient().post(
            "/api/crm/public/enquiry",
            {
                "name": "Waiter",
                "phone": "9876540301",
                "consent": True,
                "window_id": str(self.window.id),
                "date": (self.today + timedelta(days=1)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        e = Enquiry.objects.get(contact__phone="+919876540301")
        self.assertEqual(e.status, Enquiry.Status.TRIAL_REQUESTED)
        self.assertIsNone(e.first_contacted_at)

        self.client.force_authenticate(self.staff)
        waiting = self.client.get("/api/enquiries?tab=waiting").json()["results"]
        self.assertIn(str(e.id), [r["id"] for r in waiting])

        created = datetime(2026, 12, 19, 10, 0, tzinfo=IST)
        self.assertFalse(is_overdue(SimpleNamespace(status=e.status, first_contacted_at=None, created_at=created), datetime(2026, 12, 19, 10, 29, tzinfo=IST)))
        self.assertTrue(is_overdue(SimpleNamespace(status=e.status, first_contacted_at=None, created_at=created), datetime(2026, 12, 19, 10, 31, tzinfo=IST)))

        Enquiry.objects.filter(pk=e.pk).update(created_at=timezone.now() - timedelta(days=3))
        overdue = self.client.get("/api/enquiries?tab=overdue").json()["results"]
        self.assertIn(str(e.id), [r["id"] for r in overdue])

        e.refresh_from_db()
        log_activity(e, Activity.Kind.CALL_OUT, "Called", actor=self.staff)
        waiting = self.client.get("/api/enquiries?tab=waiting").json()["results"]
        overdue = self.client.get("/api/enquiries?tab=overdue").json()["results"]
        self.assertNotIn(str(e.id), [r["id"] for r in waiting])
        self.assertNotIn(str(e.id), [r["id"] for r in overdue])

    def test_closed_statuses_never_overdue(self):
        created = datetime(2026, 12, 19, 10, 0, tzinfo=IST)
        now = datetime(2026, 12, 19, 15, 0, tzinfo=IST)
        for st in (Enquiry.Status.ENROLLED, Enquiry.Status.LOST):
            self.assertFalse(is_overdue(SimpleNamespace(status=st, first_contacted_at=None, created_at=created), now))


class StaffTrialSetsFirstContactTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.staff = make_user("staff_rf2", User.Role.STAFF, 2)
        self.inst = make_user("inst_rf2", User.Role.INSTRUCTOR, 3)
        self.car = Vehicle.objects.create(
            name="Car RF", registration_number="MH12RF0001", vehicle_type="CAR",
            make_model="Swift", is_dual_control=True,
        )
        self.window = TrialWindow.objects.create(
            date=self.today, start_time=time(10, 0), vehicle_type="CAR", capacity=3
        )

    def test_confirm_sets_first_contacted_at(self):
        e, _ = intake(phone="9876540311", name="C1", source=Enquiry.Source.WEBSITE)
        req = request_trial(e, self.window, self.today, actor=None, today=self.today)
        e.refresh_from_db()
        self.assertIsNone(e.first_contacted_at)
        confirm(req, instructor=self.inst, vehicle=self.car, actor=self.staff)
        e.refresh_from_db()
        self.assertIsNotNone(e.first_contacted_at)

    def test_book_by_staff_sets_first_contacted_at(self):
        e, _ = intake(phone="9876540312", name="C2", source=Enquiry.Source.WEBSITE)
        book_by_staff(e, self.window, self.today, instructor=self.inst, vehicle=self.car, actor=self.staff, today=self.today)
        e.refresh_from_db()
        self.assertIsNotNone(e.first_contacted_at)


class PublicCoursesTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_courses_endpoint_anonymous_active_only(self):
        make_course("CAR_LEARNER", "CAR")
        c2 = make_course("REFRESHER", "CAR")
        c2.is_active = False
        c2.save()
        res = self.client.get("/api/crm/public/courses")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(
            set(data[0].keys()),
            {"id", "code", "name", "vehicle_type", "price_paise", "pricing"},
        )

    def test_enquiry_with_course_id_stores_course(self):
        course = make_course()
        res = self.client.post(
            "/api/crm/public/enquiry",
            {"name": "Z", "phone": "9876540321", "consent": True, "course_id": str(course.id)},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(Enquiry.objects.get(contact__phone="+919876540321").course_interest_id, course.id)

    def test_scooter_course_child_16_no_age_pending(self):
        course = make_course("TWO_WHEELER", "SCOOTER")
        dob = timezone.localdate().replace(year=timezone.localdate().year - 17)
        res = self.client.post(
            "/api/crm/public/enquiry",
            {
                "name": "Parent", "phone": "9876540322", "consent": True,
                "course_id": str(course.id), "for_whom": "CHILD",
                "learner_name": "Kid", "learner_date_of_birth": dob.isoformat(),
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        e = Enquiry.objects.get(contact__phone="+919876540322")
        self.assertNotIn(Enquiry.Tag.AGE_PENDING, e.tags)


class ConcurrencyGuardTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.staff = make_user("staff_rf3", User.Role.STAFF, 4)
        self.inst = make_user("inst_rf3", User.Role.INSTRUCTOR, 5)
        self.car = Vehicle.objects.create(
            name="Car RF3", registration_number="MH12RF0003", vehicle_type="CAR",
            make_model="Swift", is_dual_control=True,
        )
        self.window = TrialWindow.objects.create(
            date=self.today, start_time=time(10, 0), vehicle_type="CAR", capacity=3
        )

    def test_convert_twice_on_stale_object(self):
        e, _ = intake(phone="9876540331", name="Conv Twice", source=Enquiry.Source.CALL)
        change_status(e, Enquiry.Status.CONTACTED, actor=self.staff)
        stale = Enquiry.objects.get(pk=e.pk)
        convert(e, actor=self.staff)
        users_before = User.objects.count()
        with self.assertRaises(ConversionError):
            convert(stale, actor=self.staff)
        self.assertEqual(User.objects.count(), users_before)

    def test_confirm_twice_on_stale_request(self):
        e, _ = intake(phone="9876540332", name="Conf Twice", source=Enquiry.Source.CALL)
        req = request_trial(e, self.window, self.today, actor=self.staff, today=self.today)
        stale = TrialRequest.objects.get(pk=req.pk)
        confirm(req, instructor=self.inst, vehicle=self.car, actor=self.staff)
        with self.assertRaises(InvalidAssignment):
            confirm(stale, instructor=self.inst, vehicle=self.car, actor=self.staff)
        self.assertEqual(Lesson.objects.filter(enquiry=e).count(), 1)


@override_settings(CRM_WHATSAPP_WEBHOOK_SECRET="secret-abc")
class WebhookSecretTests(TestCase):
    def test_non_ascii_header_is_403(self):
        res = APIClient().post(
            "/api/crm/whatsapp/inbound",
            {"from": "9876540341", "body": "hi", "message_id": "m-1"},
            format="json",
            HTTP_X_WEBHOOK_SECRET="sécret-ü",
        )
        self.assertEqual(res.status_code, 403)

    def test_missing_header_403_and_valid_ok(self):
        c = APIClient()
        payload = {"from": "9876540342", "body": "hi", "message_id": "m-2"}
        self.assertEqual(c.post("/api/crm/whatsapp/inbound", payload, format="json").status_code, 403)
        self.assertEqual(
            c.post("/api/crm/whatsapp/inbound", payload, format="json", HTTP_X_WEBHOOK_SECRET="secret-abc").status_code,
            201,
        )


class CacheTableMigrationTests(TestCase):
    def test_migration_exists(self):
        import importlib

        mod = importlib.import_module("apps.crm.migrations.0005_create_cache_table")
        self.assertTrue(hasattr(mod, "Migration"))


class SmallRulesTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.staff = make_user("staff_rf4", User.Role.STAFF, 6)
        self.inst = make_user("inst_rf4", User.Role.INSTRUCTOR, 7)
        self.today = timezone.localdate()
        self.car = Vehicle.objects.create(
            name="Car RF4", registration_number="MH12RF0004", vehicle_type="CAR",
            make_model="Swift", is_dual_control=True,
        )
        self.window = TrialWindow.objects.create(
            date=self.today, start_time=time(10, 0), vehicle_type="CAR", capacity=5
        )

    # a. duty
    def test_duty_false_string_means_off(self):
        self.client.force_authenticate(self.staff)
        r = self.client.post("/api/crm/duty", {"on": True}, format="json")
        self.assertTrue(r.json()["on_duty"])
        r = self.client.post("/api/crm/duty", {"on": "false"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["on_duty"])
        r = self.client.post("/api/crm/duty", {"on": "0"}, format="json")
        self.assertFalse(r.json()["on_duty"])

    def test_duty_invalid_400(self):
        self.client.force_authenticate(self.staff)
        r = self.client.post("/api/crm/duty", {"on": "maybe"}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post("/api/crm/duty", {}, format="json")
        self.assertEqual(r.status_code, 400)

    # b. closed enquiries
    def test_staff_trial_actions_rejected_for_closed(self):
        self.client.force_authenticate(self.staff)
        for st, ph in ((Enquiry.Status.LOST, "9876540351"), (Enquiry.Status.ENROLLED, "9876540352")):
            e, _ = intake(phone=ph, name="Closed", source=Enquiry.Source.CALL)
            Enquiry.objects.filter(pk=e.pk).update(status=st)
            r = self.client.post(
                f"/api/enquiries/{e.id}/trial-request",
                {"window_id": str(self.window.id), "date": self.today.isoformat()},
                format="json",
            )
            self.assertEqual(r.status_code, 400, st)
            r = self.client.post(
                f"/api/enquiries/{e.id}/book-trial",
                {
                    "window_id": str(self.window.id), "date": self.today.isoformat(),
                    "instructor_id": str(self.inst.id), "vehicle_id": str(self.car.id),
                },
                format="json",
            )
            self.assertEqual(r.status_code, 400, st)

    # c. mark_done
    def _trial_lesson(self, phone, on_date=None):
        on_date = on_date or self.today
        w = TrialWindow.objects.create(date=on_date, start_time=time(0, 5), vehicle_type="CAR", capacity=5)
        e, _ = intake(phone=phone, name="MD", source=Enquiry.Source.CALL)
        req = request_trial(e, w, on_date, actor=self.staff, today=on_date)
        return confirm(req, instructor=self.inst, vehicle=self.car, actor=self.staff)

    def test_mark_done_ok_then_already_completed(self):
        lesson = self._trial_lesson("9876540361")
        mark_done(lesson, verdict="READY_TO_ENROL", actor=self.staff)
        lesson.refresh_from_db()
        self.assertEqual(lesson.status, Lesson.Status.COMPLETED)
        with self.assertRaises(ValueError):
            mark_done(lesson, verdict="READY_TO_ENROL", actor=self.staff)

    def test_mark_done_cancelled_rejected(self):
        lesson = self._trial_lesson("9876540362")
        Lesson.objects.filter(pk=lesson.pk).update(status=Lesson.Status.CANCELLED)
        lesson.refresh_from_db()
        with self.assertRaises(ValueError):
            mark_done(lesson, verdict="READY_TO_ENROL", actor=self.staff)

    def test_mark_done_future_rejected_via_api(self):
        e, _ = intake(phone="9876540363", name="Fut", source=Enquiry.Source.CALL)
        req = request_trial(e, self.window, self.today, actor=self.staff, today=self.today)
        lesson = confirm(req, instructor=self.inst, vehicle=self.car, actor=self.staff)
        future = timezone.now() + timedelta(days=3)
        Lesson.objects.filter(pk=lesson.pk).update(start=future, end=future + timedelta(minutes=45))
        self.client.force_authenticate(self.inst)
        r = self.client.post(
            f"/api/crm/my-trials/{lesson.id}/done", {"verdict": "READY_TO_ENROL"}, format="json"
        )
        self.assertEqual(r.status_code, 400)
        lesson.refresh_from_db()
        self.assertEqual(lesson.status, Lesson.Status.SCHEDULED)

    # d. follow-up assignee
    def test_followup_assignee_must_be_staff_or_owner(self):
        e, _ = intake(phone="9876540371", name="FU", source=Enquiry.Source.CALL)
        self.client.force_authenticate(self.staff)
        due = (timezone.now() + timedelta(days=1)).isoformat()
        r = self.client.post(
            "/api/crm/followups",
            {"enquiry": str(e.id), "due_at": due, "assigned_to": str(self.inst.id), "note": "x"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)
        r = self.client.post(
            "/api/crm/followups",
            {"enquiry": str(e.id), "due_at": due, "assigned_to": str(self.staff.id), "note": "x"},
            format="json",
        )
        self.assertEqual(r.status_code, 201)

    # e. consent integrity
    def test_public_consent_does_not_overwrite_and_logs_note(self):
        c = Contact.objects.create(
            phone="+919876540381", name="Old",
            consent_at=timezone.now() - timedelta(days=30), consent_version="v0",
        )
        old = c.consent_at
        res = APIClient().post(
            "/api/crm/public/enquiry",
            {"name": "Old", "phone": "9876540381", "consent": True, "consent_version": "v2"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        c.refresh_from_db()
        self.assertEqual(c.consent_version, "v0")
        self.assertEqual(c.consent_at, old)
        e = Enquiry.objects.get(contact=c)
        self.assertTrue(
            e.activities.filter(
                kind=Activity.Kind.NOTE, summary="Consent given (version v2) via public form"
            ).exists()
        )
