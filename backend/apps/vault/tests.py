from django.contrib import admin
from django.test import TestCase

from .models import Document


class DocumentAdminTests(TestCase):
    def test_admin_excludes_nonce_and_wrapped_key(self):
        doc_admin = admin.site._registry[Document]
        self.assertIn("nonce", doc_admin.exclude)
        self.assertIn("wrapped_key", doc_admin.exclude)
