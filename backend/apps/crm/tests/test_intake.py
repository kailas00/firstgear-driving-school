from django.test import TestCase

from apps.crm.intake import intake
from apps.crm.models import Activity, Contact, Enquiry
from apps.crm.phone import InvalidPhone


class IntakeTests(TestCase):
    def test_intake_same_person_three_formats(self):
        e1, created1 = intake(
            phone="9876543210",
            name="Riya Kulkarni",
            source=Enquiry.Source.CALL,
            activity_kind=Activity.Kind.CALL_IN,
            summary="First call",
        )
        e2, created2 = intake(
            phone="098765 43210",
            name="Riya K.",
            source=Enquiry.Source.WHATSAPP,
            activity_kind=Activity.Kind.WHATSAPP_IN,
            summary="WhatsApp follow-up",
        )
        e3, created3 = intake(
            phone="+91 98765-43210",
            name="",
            source=Enquiry.Source.WEBSITE,
            activity_kind=Activity.Kind.NOTE,
            summary="Website submission",
        )

        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertFalse(created3)
        self.assertEqual(e1.id, e2.id)
        self.assertEqual(e1.id, e3.id)
        self.assertEqual(Contact.objects.count(), 1)
        self.assertEqual(Enquiry.objects.count(), 1)
        self.assertEqual(Activity.objects.filter(enquiry=e1).count(), 3)
        self.assertEqual(e1.name, "Riya Kulkarni")
        self.assertEqual(e1.phone, "+919876543210")

    def test_lost_enquiry_then_new_intake(self):
        e1, created1 = intake(
            phone="9876543211",
            name="Sagar Patil",
            source=Enquiry.Source.CALL,
        )
        self.assertTrue(created1)
        e1.status = Enquiry.Status.LOST
        e1.lost_reason = Enquiry.LostReason.PRICE
        e1.save(update_fields=["status", "lost_reason", "updated_at"])

        e2, created2 = intake(
            phone="+91 98765 43211",
            name="Sagar Patil",
            source=Enquiry.Source.WHATSAPP,
        )
        self.assertTrue(created2)
        self.assertNotEqual(e1.id, e2.id)
        self.assertEqual(e1.contact_id, e2.contact_id)
        e1.refresh_from_db()
        self.assertEqual(e1.status, Enquiry.Status.LOST)
        self.assertEqual(e2.status, Enquiry.Status.NEW)
        self.assertEqual(Contact.objects.count(), 1)
        self.assertEqual(Enquiry.objects.count(), 2)

    def test_intake_invalid_phone_raises(self):
        with self.assertRaises(InvalidPhone):
            intake(
                phone="12345",
                name="Bad Phone",
                source=Enquiry.Source.CALL,
            )
        self.assertEqual(Contact.objects.count(), 0)
        self.assertEqual(Enquiry.objects.count(), 0)
