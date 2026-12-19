from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.crm.models import Contact
from apps.crm.phone import InvalidPhone, normalize_phone


class PhoneAndContactTests(TestCase):
    def test_normalize_variants_same_contact(self):
        self.assertEqual(normalize_phone("9876543210"), "+919876543210")
        self.assertEqual(normalize_phone("098765 43210"), "+919876543210")
        self.assertEqual(normalize_phone("+91 98765-43210"), "+919876543210")
        self.assertEqual(
            normalize_phone("9876543210"),
            normalize_phone("+91 98765-43210"),
        )

    def test_normalize_invalid_short_number_raises(self):
        with self.assertRaises(InvalidPhone):
            normalize_phone("12345")

    def test_normalize_empty_raises(self):
        with self.assertRaises(InvalidPhone):
            normalize_phone("")
        with self.assertRaises(InvalidPhone):
            normalize_phone("   ")

    def test_normalize_garbage_raises(self):
        with self.assertRaises(InvalidPhone):
            normalize_phone("not-a-phone")

    def test_normalize_landline_raises(self):
        with self.assertRaises(InvalidPhone):
            normalize_phone("02025551234")

    def test_contact_duplicate_phone_raises_integrity_error(self):
        Contact.objects.create(phone="+919876543210", name="Asha Deshmukh")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Contact.objects.create(phone="+919876543210", name="Asha Duplicate")
