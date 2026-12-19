from datetime import date

from django.test import SimpleTestCase

from apps.accounts.models import User
from apps.vault.models import Document
from apps.vault.requirements import _is_under_18, can_transition


class RequirementRuleTests(SimpleTestCase):
    def test_learner_can_submit_but_never_verify(self):
        self.assertTrue(can_transition(Document.Status.PENDING, Document.Status.SUBMITTED, User.Role.LEARNER))
        self.assertTrue(can_transition(Document.Status.REJECTED, Document.Status.SUBMITTED, User.Role.LEARNER))
        self.assertTrue(
            can_transition(Document.Status.REPLACEMENT_REQUIRED, Document.Status.SUBMITTED, User.Role.LEARNER)
        )
        self.assertFalse(can_transition(Document.Status.SUBMITTED, Document.Status.VERIFIED, User.Role.LEARNER))
        self.assertFalse(can_transition(Document.Status.UNDER_REVIEW, Document.Status.VERIFIED, User.Role.LEARNER))

    def test_staff_and_owner_review_transitions(self):
        for role in (User.Role.STAFF, User.Role.OWNER):
            self.assertTrue(can_transition(Document.Status.SUBMITTED, Document.Status.UNDER_REVIEW, role))
            self.assertTrue(can_transition(Document.Status.UNDER_REVIEW, Document.Status.VERIFIED, role))
            self.assertTrue(can_transition(Document.Status.UNDER_REVIEW, Document.Status.REJECTED, role))
            self.assertTrue(
                can_transition(Document.Status.UNDER_REVIEW, Document.Status.REPLACEMENT_REQUIRED, role)
            )
            self.assertFalse(can_transition(Document.Status.PENDING, Document.Status.VERIFIED, role))

    def test_under_18_check(self):
        today = date(2026, 12, 19)
        self.assertTrue(_is_under_18(date(2009, 1, 1), today))
        self.assertFalse(_is_under_18(date(2008, 12, 19), today))
        self.assertFalse(_is_under_18(None, today))
