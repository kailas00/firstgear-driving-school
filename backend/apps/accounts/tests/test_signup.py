from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import InstructorProfile, User
from apps.accounts.signup import _split_name


class SignupHelperUnitTests(SimpleTestCase):
    def test_split_name(self):
        self.assertEqual(_split_name("Aarav Kulkarni"), ("Aarav", "Kulkarni"))
        self.assertEqual(_split_name("Priya"), ("Priya", ""))
        self.assertEqual(_split_name("  Meera  Rao  Patil "), ("Meera", "Rao Patil"))


@override_settings(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
)
class PublicInstructorTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_public_instructors_hides_private_fields_and_non_flagged(self):
        u_show = User.objects.create_user(
            username="inst_show",
            first_name="Sunita",
            last_name="Deshmukh",
            email="sunita@secret.test",
            phone="+919876505555",
            role=User.Role.INSTRUCTOR,
        )
        u_hide = User.objects.create_user(
            username="inst_hide",
            first_name="Hidden",
            last_name="Secret",
            email="hidden@secret.test",
            phone="+919876506666",
            role=User.Role.INSTRUCTOR,
        )
        InstructorProfile.objects.create(
            user=u_show, show_on_website=True, public_bio="Calm trainer", teaches_car=True
        )
        InstructorProfile.objects.create(user=u_hide, show_on_website=False)

        r = self.client.get("/api/public/instructors")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data), 1)
        row = r.data[0]
        self.assertEqual(row["first_name"], "Sunita")
        self.assertNotIn("phone", row)
        self.assertNotIn("email", row)
        self.assertNotIn("last_name", row)
        self.assertNotIn("Deshmukh", str(row))
