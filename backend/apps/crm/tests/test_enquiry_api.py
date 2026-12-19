from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.crm.assignment import set_duty
from apps.crm.intake import intake
from apps.crm.models import Activity, Enquiry

COMPAT_FIELDS = {
    "id",
    "name",
    "phone",
    "source",
    "course_interest",
    "course_interest_name",
    "has_learner_licence",
    "preferred_time",
    "pickup_address",
    "status",
    "notes",
    "created_at",
}


class EnquiryApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(
            username="owner_crm",
            password="TestPassword!123",
            email="owner_crm@test.local",
            phone="+919933001001",
            role=User.Role.OWNER,
        )
        self.staff1 = User.objects.create_user(
            username="staff1_crm",
            password="TestPassword!123",
            email="staff1_crm@test.local",
            phone="+919933001002",
            role=User.Role.STAFF,
        )
        self.staff2 = User.objects.create_user(
            username="staff2_crm",
            password="TestPassword!123",
            email="staff2_crm@test.local",
            phone="+919933001003",
            role=User.Role.STAFF,
        )
        self.instructor = User.objects.create_user(
            username="inst_crm",
            password="TestPassword!123",
            email="inst_crm@test.local",
            phone="+919933001004",
            role=User.Role.INSTRUCTOR,
        )
        self.learner = User.objects.create_user(
            username="lrn_crm",
            password="TestPassword!123",
            email="lrn_crm@test.local",
            phone="+919933001005",
            role=User.Role.LEARNER,
        )
        self.parent = User.objects.create_user(
            username="par_crm",
            password="TestPassword!123",
            email="par_crm@test.local",
            phone="+919933001006",
            role=User.Role.PARENT,
        )
        self.mechanic = User.objects.create_user(
            username="mech_crm",
            password="TestPassword!123",
            email="mech_crm@test.local",
            phone="+919933001007",
            role=User.Role.MECHANIC,
        )

    def test_instructor_learner_parent_mechanic_get_403(self):
        for user in (self.instructor, self.learner, self.parent, self.mechanic):
            self.client.force_authenticate(user=user)
            self.assertEqual(self.client.get("/api/enquiries").status_code, 403)
            self.assertEqual(self.client.get("/api/crm/contacts").status_code, 403)
            self.assertEqual(self.client.get("/api/crm/followups").status_code, 403)
            self.assertEqual(self.client.get("/api/crm/duty").status_code, 403)

    def test_staff_create_uses_intake_dedup(self):
        self.client.force_authenticate(user=self.staff1)
        payload = {
            "name": "Meera Joshi",
            "phone": "9876543210",
            "source": Enquiry.Source.CALL,
        }
        r1 = self.client.post("/api/enquiries", payload, format="json")
        r2 = self.client.post(
            "/api/enquiries",
            {**payload, "phone": "+91 98765-43210", "source": Enquiry.Source.WHATSAPP},
            format="json",
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r1.json()["id"], r2.json()["id"])
        self.assertEqual(Enquiry.objects.count(), 1)

    def test_compat_fields_present(self):
        self.client.force_authenticate(user=self.staff1)
        res = self.client.post(
            "/api/enquiries",
            {"name": "Ankit", "phone": "9876543299", "source": Enquiry.Source.WALK_IN},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(COMPAT_FIELDS.issubset(set(res.json().keys())))

    def test_tab_mine_and_waiting(self):
        set_duty(self.staff1, True)
        e1, _ = intake(phone="9876500101", name="Mine New", source=Enquiry.Source.CALL)
        self.client.force_authenticate(user=self.staff1)
        self.client.post(
            f"/api/enquiries/{e1.id}/activities",
            {"kind": Activity.Kind.CALL_OUT, "summary": "Called and explained"},
            format="json",
        )
        e1.refresh_from_db()
        self.assertEqual(e1.status, Enquiry.Status.CONTACTED)
        self.assertIsNotNone(e1.first_contacted_at)

        intake(phone="9876500102", name="Other New", source=Enquiry.Source.WEBSITE)
        mine = self.client.get("/api/enquiries?tab=mine").json()["results"]
        waiting = self.client.get("/api/enquiries?tab=waiting").json()["results"]
        self.assertEqual(len(mine), 2)
        self.assertEqual(len(waiting), 1)
        self.assertEqual(waiting[0]["name"], "Other New")

    def test_claim_conflict_409(self):
        set_duty(self.staff1, True)
        e, _ = intake(phone="9876500103", name="Fresh Assigned", source=Enquiry.Source.CALL)
        self.client.force_authenticate(user=self.staff2)
        res = self.client.post(f"/api/enquiries/{e.id}/claim")
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)

        # Backdate so it is overdue -> claim succeeds
        Enquiry.objects.filter(pk=e.pk).update(created_at=timezone.now() - timedelta(days=2))
        res_ok = self.client.post(f"/api/enquiries/{e.id}/claim")
        self.assertEqual(res_ok.status_code, status.HTTP_200_OK)
        e.refresh_from_db()
        self.assertEqual(e.assigned_to_id, self.staff2.id)

    def test_reassign_owner_only(self):
        e, _ = intake(phone="9876500104", name="Reassign Test", source=Enquiry.Source.CALL)
        self.client.force_authenticate(user=self.staff1)
        self.assertEqual(
            self.client.post(
                f"/api/enquiries/{e.id}/reassign",
                {"user_id": str(self.staff2.id)},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.owner)
        res = self.client.post(
            f"/api/enquiries/{e.id}/reassign",
            {"user_id": str(self.staff2.id)},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        e.refresh_from_db()
        self.assertEqual(e.assigned_to_id, self.staff2.id)

    def test_staff_cannot_delete(self):
        e, _ = intake(phone="9876500105", name="Delete Test", source=Enquiry.Source.CALL)
        self.client.force_authenticate(user=self.staff1)
        self.assertEqual(
            self.client.delete(f"/api/enquiries/{e.id}").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(
            self.client.delete(f"/api/enquiries/{e.id}").status_code,
            status.HTTP_204_NO_CONTENT,
        )
