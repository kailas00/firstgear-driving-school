from django.test import SimpleTestCase

from apps.core.csv import safe_csv_cell
from apps.reports.services import compute_payroll_amount_paise


class ReportsHelperTests(SimpleTestCase):
    def test_safe_csv_cell_neutralises_formula(self):
        self.assertEqual(safe_csv_cell("=SUM(A1:A2)"), "'=SUM(A1:A2)")
        self.assertEqual(safe_csv_cell("+123"), "'+123")
        self.assertEqual(safe_csv_cell("-cmd"), "'-cmd")
        self.assertEqual(safe_csv_cell("@evil"), "'@evil")
        self.assertEqual(safe_csv_cell("Normal"), "Normal")

    def test_payroll_math(self):
        self.assertEqual(compute_payroll_amount_paise(90, 40000), 60000)
        self.assertEqual(compute_payroll_amount_paise(60, 40000, 5000), 45000)
        self.assertEqual(compute_payroll_amount_paise(0, 40000, 0), 0)
