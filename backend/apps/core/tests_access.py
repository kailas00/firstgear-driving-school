"""Who may open what. One table for the whole API, checked for every role.

Adding a route without adding it here fails `test_every_route_is_listed`, so access is
always a decision somebody made.
"""

import uuid

from django.test import TestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.billing.services import create_enrollment_invoice
from apps.learners.models import Learner, ParentLink
from apps.lessons.booking import book_lesson
from apps.lessons.tests_scenarios import CAR, School

O, S, I, L, P = "OWNER", "STAFF", "INSTRUCTOR", "LEARNER", "PARENT"
ROLES = (O, S, I, L, P)
OFFICE, FAMILY, ALL = {O, S}, {L, P}, set(ROLES)
PUBLIC = "public"

# (method, route name) -> roles let through the door. What each may see inside is tested below.
ACCESS = {
    # accounts
    ("GET", "team-list-create"): {O}, ("POST", "team-list-create"): {O}, ("PATCH", "team-detail"): {O},
    ("GET", "instructor-list"): OFFICE, ("GET", "public-instructors"): PUBLIC,
    ("GET", "auth-me"): ALL, ("PATCH", "auth-me-preferences"): ALL,
    # courses and cars
    ("GET", "course-list"): ALL, ("GET", "course-detail"): ALL,
    ("GET", "vehicle-list"): {O, S, I}, ("POST", "vehicle-list"): OFFICE,
    ("GET", "fleet-breakdown-list"): {O, S, I}, ("POST", "fleet-breakdown-list"): {O, S, I},
    ("POST", "fleet-breakdown-resolve"): OFFICE,
    ("GET", "fleet-alerts"): OFFICE,
    ("GET", "fleet-fine-list"): OFFICE, ("POST", "fleet-fine-list"): OFFICE,
    ("GET", "fleet-fuel-log-list"): {O, S, I}, ("POST", "fleet-fuel-log-list"): {O, S, I},
    ("GET", "fleet-mechanic-list"): {O, S, I}, ("POST", "fleet-mechanic-list"): OFFICE,
    # money
    ("GET", "billing-invoice-list"): {O, S, L, P}, ("POST", "billing-invoice-list"): OFFICE,
    ("POST", "billing-payment-reverse"): {O}, ("GET", "billing-payroll"): {O},
    ("GET", "reports-revenue"): {O}, ("GET", "reports-revenue-csv"): {O}, ("GET", "reports-vehicles"): {O},
    ("GET", "reports-fuel-estimate"): OFFICE, ("GET", "reports-expenses"): OFFICE,
    ("DELETE", "reports-expense-detail"): {O},
    ("GET", "reports-payroll"): {O}, ("POST", "reports-payroll-generate"): {O},
    ("PATCH", "reports-payroll-line"): {O}, ("POST", "reports-payroll-approve"): {O},
    ("POST", "reports-payroll-mark-paid"): {O}, ("GET", "reports-payroll-mine"): {I},
    ("GET", "insights-summary"): {O}, ("GET", "audit-list"): {O},
    # enquiries
    ("GET", "enquiry-list"): OFFICE, ("GET", "enquiry-detail"): OFFICE, ("POST", "enquiry-activities"): OFFICE,
    ("POST", "enquiry-book-trial"): OFFICE, ("POST", "enquiry-claim"): OFFICE,
    ("POST", "enquiry-convert-enquiry"): OFFICE, ("POST", "enquiry-reassign"): {O},
    ("POST", "enquiry-set-status"): OFFICE, ("POST", "enquiry-trial-request"): OFFICE,
    ("GET", "crm-contact-detail"): OFFICE, ("GET", "crm-followup-detail"): OFFICE,
    ("POST", "crm-followup-mark-done"): OFFICE, ("POST", "crm-trial-request-confirm-request"): OFFICE,
    ("POST", "crm-trial-request-decline-request"): OFFICE, ("GET", "crm-trial-request-detail"): OFFICE,
    ("GET", "crm-trial-window-detail"): OFFICE, ("DELETE", "crm-trial-window-detail"): {O},
    ("GET", "audit-detail"): {O}, ("GET", "vault-requirement-config-detail"): {O},
    ("GET", "vehicle-detail"): {O, S, I}, ("PATCH", "vehicle-detail"): OFFICE, ("POST", "vehicle-papers"): OFFICE,
    ("DELETE", "fleet-mechanic-detail"): OFFICE, ("DELETE", "fleet-fuel-log-detail"): {O}, ("GET", "crm-contact-list"): OFFICE, ("GET", "crm-followup-list"): OFFICE,
    ("GET", "crm-trial-request-list"): OFFICE, ("GET", "crm-duty"): OFFICE,
    ("GET", "crm-trial-window-list"): OFFICE, ("POST", "crm-trial-window-list"): {O},
    ("GET", "crm-my-trials"): {O, S, I}, ("POST", "crm-my-trial-done"): {O, S, I},
    ("GET", "crm-report-summary"): {O}, ("GET", "crm-report-export-csv"): {O},
    ("GET", "crm-public-courses"): PUBLIC, ("GET", "crm-public-trial-slots"): PUBLIC,
    # learners
    ("GET", "learner-list"): OFFICE, ("GET", "learner-overview"): OFFICE, ("POST", "learner-enroll"): OFFICE,
    ("GET", "learner-guardians-read"): OFFICE,
    ("GET", "my-guardians"): {L}, ("POST", "my-guardians"): {L}, ("PATCH", "my-guardian-detail"): {L},
    ("GET", "my-purchase"): {L}, ("POST", "my-purchase"): {L}, ("POST", "my-purchase-cancel"): {L},
    ("GET", "learner-my-progress"): {L},
    ("GET", "privacy-learner-search"): OFFICE,
    # lessons
    ("GET", "lesson-list"): ALL, ("POST", "lesson-list"): {O, S, L},
    ("GET", "lessons-instructor-overview"): {I}, ("GET", "lessons-credits-me"): FAMILY,
    ("POST", "lesson-start-pin"): {I}, ("POST", "lesson-complete"): {I},
    ("POST", "lessons-simulator-log"): OFFICE,
    ("GET", "enrollment-credits"): OFFICE, ("POST", "enrollment-credits-adjust"): OFFICE,
    # Instructors get an empty list from these two; PrivacyTests covers who sees what.
    ("GET", "lessons-needs-new-time"): ALL, ("GET", "lessons-waitlist"): ALL,
    # breakdowns, service and leave
    ("GET", "recovery-maintenance-list"): OFFICE, ("POST", "recovery-maintenance-complete"): OFFICE,
    ("POST", "recovery-maintenance-appointments"): OFFICE,
    ("GET", "recovery-plans-list"): OFFICE, ("GET", "recovery-plan-detail"): OFFICE,
    ("POST", "recovery-plan-approve"): OFFICE, ("GET", "recovery-plan-report"): OFFICE,
    ("POST", "recovery-maintenance-list"): OFFICE, ("GET", "office-home"): OFFICE,
    ("GET", "time-off"): {O, S, I}, ("POST", "time-off"): {O, S, I}, ("DELETE", "time-off-detail"): {O, S, I},
    ("POST", "time-off-decide"): OFFICE,
    # licences and papers
    ("GET", "licensing-deadlines"): {O, S, L, P}, ("POST", "licensing-test-attempts"): OFFICE,
    ("POST", "licensing-test-result"): OFFICE,
    ("GET", "vault-document-list"): {O, S, L, P}, ("GET", "vault-missing"): OFFICE,
    ("GET", "vault-requirement-config-list"): {O}, ("POST", "vault-document-status"): OFFICE,
    ("POST", "vault-learner-erase"): {O},
    # practice and map
    ("POST", "practice-test-start"): {L}, ("POST", "practice-test-submit"): {L},
    ("GET", "practice-readiness-me"): {L},
    ("PATCH", "learner-me-pickup"): {L, S, O}, ("POST", "tracking-lesson-ping"): {I},
    ("POST", "tracking-lesson-on-my-way"): {I}, ("POST", "tracking-routes"): OFFICE,
    ("GET", "notices-me"): ALL,
}
# Reached through another check: per-person rules, a shared secret, or open by design.
CHECKED_ELSEWHERE = {
    "instructor-detail", "lesson-detail", "lesson-start", "lesson-no-show", "lesson-report", "lesson-cancel",
    "billing-razorpay-webhook",
}


def routes(patterns=None, prefix=""):
    for p in patterns if patterns is not None else get_resolver().url_patterns:
        if isinstance(p, URLResolver):
            if str(p.pattern) != "admin/":
                yield from routes(p.url_patterns, prefix + str(p.pattern))
        elif isinstance(p, URLPattern) and p.name:
            yield p.name


@override_settings(DEMO_MODE=False)
class AccessTableTests(TestCase):
    def setUp(self):
        self.users = {
            r: User.objects.create_user(
                username=f"acc_{r.lower()}", password="x", role=r, phone=f"+91700000010{n}"
            )
            for n, r in enumerate(ROLES)
        }
        Learner.objects.create(user=self.users[L])

    def _path(self, name):
        from django.urls import NoReverseMatch, reverse

        nid = uuid.uuid4()
        for kwargs in ({}, *({k: nid} for k in (
            "pk", "user_id", "payment_id", "lesson_id", "learner_id", "link_id", "enrollment_id", "expense_id",
            "line_id", "run_id", "session_id", "task_id", "plan_id", "attempt_id", "document_id", "route_id",
        ))):
            try:
                return reverse(name, kwargs=kwargs)
            except NoReverseMatch:
                continue
        raise AssertionError(f"No path for {name}")

    def test_table(self):
        wrong = []
        for (method, name), allowed in ACCESS.items():
            path = self._path(name)
            for role in (None, *ROLES):
                api = APIClient(raise_request_exception=False)
                if role:
                    api.force_authenticate(User.objects.get(pk=self.users[role].pk))
                code = api.generic(method, path, "{}", content_type="application/json").status_code
                let_in = code not in (401, 403)
                should = allowed == PUBLIC or role in allowed
                if let_in != should or code >= 500:
                    wrong.append(f"{method} {path} as {role}: {code}, expected {'in' if should else 'refused'}")
        self.assertEqual(wrong, [], "\n" + "\n".join(wrong))

    def test_every_route_is_listed(self):
        listed = {name for _, name in ACCESS} | CHECKED_ELSEWHERE
        missing = sorted(
            {n for n in routes() if n not in listed and not n.startswith(("auth-", "cron-")) and n not in PER_RECORD}
        )
        self.assertEqual(missing, [], "Add these to ACCESS, CHECKED_ELSEWHERE or PER_RECORD")


# Rules that depend on whose record it is, not only on the role. Tested in PrivacyTests.
PER_RECORD = {
    "api-root", "health", "notices-read", "crm-public-enquiry",
    "billing-invoice-detail", "billing-invoice-checkout", "billing-invoice-checkout-verify",
    "billing-invoice-demo-pay", "billing-invoice-pdf", "billing-invoice-upi", "billing-invoice-payments",
    "lesson-pin", "lesson-move", "lesson-slots", "lessons-waitlist-leave", "learner-detail", "learner-progress",
    "practice-readiness", "privacy-learner-overview", "privacy-learner-export",
    "vault-document-detail", "vault-document-download", "vault-checklist", "vault-requirements",
    "tracking-lesson-latest", "tracking-lesson-simulate-step", "tracking-routes", "tracking-route-detail",
    "tracking-road-route", "tracking-demo-live",
}


class PrivacyTests(TestCase):
    """Two families and two instructors. Nobody sees across."""

    def setUp(self):
        self.s = School()
        self.inst, self.other_inst = self.s.instructor(), self.s.instructor()
        self.s.vehicle(), self.s.vehicle()
        self.anna, self.ben = self.s.learner(), self.s.learner()
        self.lesson = book_lesson(self.anna, self.s.at(9), CAR, instructor=self.inst)
        self.bill = create_enrollment_invoice(self.anna.enrollments.first())
        self.parent = User.objects.create_user(username="pp", password="x", role=P, phone="+917000000201")
        self.link = ParentLink.objects.create(parent=self.parent, learner=self.anna)

    def _as(self, user):
        api = APIClient()
        api.force_authenticate(User.objects.get(pk=user.pk))
        return api

    def _private(self):
        b, l, a, e = self.bill.id, self.lesson.id, self.anna.id, self.anna.enrollments.first().id
        return [
            ("get", f"/api/billing/invoices/{b}"), ("get", f"/api/billing/invoices/{b}/pdf"),
            ("get", f"/api/billing/invoices/{b}/upi"), ("get", f"/api/billing/invoices/{b}/checkout"),
            ("post", f"/api/billing/invoices/{b}/checkout"), ("post", f"/api/billing/invoices/{b}/checkout/verify"),
            ("get", f"/api/lessons/{l}/pin"), ("post", f"/api/lessons/{l}/cancel"),
            ("post", f"/api/lessons/{l}/move"), ("get", f"/api/tracking/lessons/{l}/latest"),
            ("get", f"/api/learners/{a}/progress"), ("get", f"/api/practice/readiness/{a}"),
            ("get", f"/api/privacy/learners/{a}/export"), ("get", f"/api/vault/checklist/{e}"),
        ]

    def _refused(self, user):
        api = self._as(user)
        for method, path in self._private():
            with self.subTest(user=user.username, path=path):
                self.assertIn(getattr(api, method)(path, {}, format="json").status_code, (403, 404))

    def test_another_learner_is_refused_everywhere(self):
        self._refused(self.ben.user)

    def test_a_parent_of_nobody_is_refused_everywhere(self):
        stranger = User.objects.create_user(username="ps", password="x", role=P, phone="+917000000202")
        self._refused(stranger)

    def test_lists_only_hold_your_own(self):
        day = self.s.at(9).date()
        for user, count in ((self.anna.user, 1), (self.ben.user, 0), (self.inst, 1), (self.other_inst, 0)):
            rows = self._as(user).get(f"/api/lessons?from={day}&to={day}").json()
            self.assertEqual(len(rows), count, user.username)
        self.assertEqual(len(self._as(self.ben.user).get("/api/billing/invoices").json()), 0)
        self.assertEqual(len(self._as(self.anna.user).get("/api/billing/invoices").json()), 1)

    def test_parent_sees_only_what_the_learner_shares(self):
        fields = [f.name for f in ParentLink._meta.fields if f.name.startswith("can_")]
        self.assertTrue(fields)
        ParentLink.objects.filter(pk=self.link.pk).update(**dict.fromkeys(fields, False))
        self._refused(self.parent)
        ParentLink.objects.filter(pk=self.link.pk).update(**dict.fromkeys(fields, True))
        self.assertEqual(self._as(self.parent).get(f"/api/billing/invoices/{self.bill.id}").status_code, 200)

    def test_another_instructor_cannot_run_the_lesson(self):
        api = self._as(self.other_inst)
        for action in ("start", "no-show", "report", "complete", "start-pin"):
            res = api.post(f"/api/lessons/{self.lesson.id}/{action}", {"pin": "0000", "ratings": []}, format="json")
            self.assertIn(res.status_code, (403, 404), action)

    def test_instructor_never_sees_money(self):
        self.assertEqual(self._as(self.inst).get(f"/api/billing/invoices/{self.bill.id}").status_code, 403)

    def test_learner_cannot_give_themself_anything(self):
        api, e = self._as(self.anna.user), self.anna.enrollments.first().id
        for path, body in (
            (f"/api/billing/invoices/{self.bill.id}/payments", {"amount_paise": 100, "method": "CASH"}),
            (f"/api/enrollments/{e}/credits/adjust", {"hours": 5, "reason": "gift"}),
        ):
            self.assertEqual(api.post(path, body, format="json").status_code, 403, path)
