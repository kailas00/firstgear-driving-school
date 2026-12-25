from datetime import date

from django.test import SimpleTestCase

from apps.recovery.engine import _score_option
from apps.recovery.maintenance import compute_countdown, detect_receipt_type


class RecoveryRuleTests(SimpleTestCase):
    def test_countdown_labels_and_states(self):
        today = date(2026, 12, 19)
        self.assertEqual(
            compute_countdown(date(2027, 1, 18), today=today)["label"],
            "Due in 30 days",
        )
        self.assertEqual(
            compute_countdown(date(2027, 1, 3), today=today)["label"],
            "Due in 15 days",
        )
        self.assertEqual(
            compute_countdown(date(2026, 12, 26), today=today)["label"],
            "Due in 7 days",
        )
        self.assertEqual(
            compute_countdown(date(2026, 12, 20), today=today)["label"],
            "Due tomorrow",
        )
        self.assertEqual(
            compute_countdown(date(2026, 12, 19), today=today)["label"],
            "Due today",
        )
        overdue = compute_countdown(date(2026, 12, 14), today=today)
        self.assertEqual(overdue["label"], "Overdue by 5 days")
        self.assertEqual(overdue["state"], "overdue")
        near = compute_countdown(date(2026, 12, 26), next_due_km=5000, current_km=5200, today=today)
        self.assertEqual(near["state"], "overdue")
        self.assertEqual(compute_countdown(None, next_due_km=5900, current_km=5000, today=today)["label"], "Due in 900 km")
        km_due = compute_countdown(date(2027, 3, 1), next_due_km=5000, current_km=5200, today=today)
        self.assertEqual(km_due["state"], "overdue")

    def test_receipt_type_validation(self):
        self.assertEqual(detect_receipt_type(b"%PDF-1.4"), ("application/pdf", ".pdf"))
        self.assertEqual(detect_receipt_type(b"\xff\xd8\xff\xe0"), ("image/jpeg", ".jpg"))
        self.assertIsNone(detect_receipt_type(b"MZ\x90\x00exe"))

    def test_option_scoring(self):
        best, reasons = _score_option(
            same_time=True, same_instructor=True, familiar_vehicle=True, shift_minutes=0
        )
        shifted, _ = _score_option(
            same_time=False, same_instructor=False, familiar_vehicle=False, shift_minutes=60
        )
        self.assertEqual(best, 75)
        self.assertIn("Same original time", reasons)
        self.assertEqual(shifted, -4)

    def test_option_reasons_day_and_distance(self):
        score, reasons = _score_option(
            same_time=False, same_instructor=False, familiar_vehicle=False,
            shift_minutes=0, extra_km=3.4, keeps_day=True,
        )
        self.assertIn("Same day", reasons)
        self.assertIn("About 3 km extra to pick up", reasons)
        self.assertEqual(score, -3 + 5)
        _, near = _score_option(
            same_time=False, same_instructor=False, familiar_vehicle=False,
            shift_minutes=0, extra_km=0.5,
        )
        self.assertFalse(any("km" in r for r in near))
