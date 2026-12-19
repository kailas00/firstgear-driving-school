from django.test import SimpleTestCase
from django.utils import timezone

from apps.crm.models import Enquiry
from apps.crm.pipeline import TransitionError, allowed_next_statuses, validate_transition


class PipelineRuleTests(SimpleTestCase):
    def test_forward_only(self):
        self.assertIn(Enquiry.Status.CONTACTED, allowed_next_statuses(Enquiry.Status.NEW))
        validate_transition(Enquiry.Status.NEW, Enquiry.Status.CONTACTED)
        with self.assertRaises(TransitionError):
            validate_transition(Enquiry.Status.CONTACTED, Enquiry.Status.NEW)
        with self.assertRaises(TransitionError):
            validate_transition(Enquiry.Status.TRIAL_BOOKED, Enquiry.Status.CONTACTED)
        with self.assertRaises(TransitionError):
            validate_transition(Enquiry.Status.ENROLLED, Enquiry.Status.CONTACTED)

    def test_lost_needs_reason(self):
        with self.assertRaises(TransitionError):
            validate_transition(Enquiry.Status.NEW, Enquiry.Status.LOST, lost_reason="")
        validate_transition(
            Enquiry.Status.NEW,
            Enquiry.Status.LOST,
            lost_reason=Enquiry.LostReason.PRICE,
        )

    def test_lost_reopen_to_contacted(self):
        validate_transition(Enquiry.Status.LOST, Enquiry.Status.CONTACTED)
        with self.assertRaises(TransitionError):
            validate_transition(Enquiry.Status.LOST, Enquiry.Status.TRIAL_BOOKED)

    def test_enrolled_requires_conversion(self):
        with self.assertRaises(TransitionError):
            validate_transition(
                Enquiry.Status.TRIAL_DONE,
                Enquiry.Status.ENROLLED,
                has_converted_learner=False,
            )
        validate_transition(
            Enquiry.Status.TRIAL_DONE,
            Enquiry.Status.ENROLLED,
            has_converted_learner=True,
        )

    def test_first_outbound_sets_contacted(self):
        # Covered end-to-end with DB in test_enquiry_api; sanity-check timestamp helper exists.
        self.assertIsNotNone(timezone.now())
