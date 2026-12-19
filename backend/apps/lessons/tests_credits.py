from django.test import SimpleTestCase

from apps.lessons.attendance import derive_attendance_pin, format_class_count_message
from apps.lessons.credits import compute_balance


class CreditArithmeticTests(SimpleTestCase):
    def test_every_ledger_kind_row(self):
        bal = compute_balance([("GRANT", 20)])
        self.assertEqual(bal, {"available": 20, "reserved": 0, "completed": 0, "total": 20})

        bal = compute_balance([("GRANT", 20), ("PURCHASE", 2)])
        self.assertEqual(bal, {"available": 22, "reserved": 0, "completed": 0, "total": 22})

        bal = compute_balance([("GRANT", 20), ("RESERVE", 1)])
        self.assertEqual(bal, {"available": 19, "reserved": 1, "completed": 0, "total": 20})

        bal = compute_balance([("GRANT", 20), ("RESERVE", 1), ("RELEASE", 1)])
        self.assertEqual(bal, {"available": 20, "reserved": 0, "completed": 0, "total": 20})

        bal = compute_balance([("GRANT", 20), ("RESERVE", 1), ("CONSUME", 1)])
        self.assertEqual(bal, {"available": 19, "reserved": 0, "completed": 1, "total": 20})

        bal = compute_balance([("GRANT", 20), ("RESERVE", 1), ("FORFEIT", 1)])
        self.assertEqual(bal, {"available": 19, "reserved": 0, "completed": 0, "total": 20})

        bal = compute_balance([("GRANT", 20), ("RESERVE", 1), ("RESTORE", 1)])
        self.assertEqual(bal, {"available": 20, "reserved": 0, "completed": 0, "total": 20})

        bal = compute_balance([("GRANT", 20), ("ADJUST", 2), ("ADJUST", -1)])
        self.assertEqual(bal, {"available": 21, "reserved": 0, "completed": 0, "total": 22})

    def test_pin_derivation_deterministic_4_digits(self):
        p1 = derive_attendance_pin("abc-123", "2026-12-19")
        p2 = derive_attendance_pin("abc-123", "2026-12-19")
        p3 = derive_attendance_pin("abc-123", "2026-12-20")
        self.assertEqual(p1, p2)
        self.assertEqual(len(p1), 4)
        self.assertTrue(p1.isdigit())
        self.assertNotEqual(p1, p3)

    def test_class_count_message_format(self):
        msg = format_class_count_message(
            first_name="Aarav",
            completed=4,
            total=20,
            remaining=16,
            next_lesson_label="21 Dec, 8:00 AM",
        )
        self.assertEqual(
            msg,
            "FirstGear Update: Aarav has completed Class 4/20. Remaining lessons: 16. Next lesson: 21 Dec, 8:00 AM.",
        )
