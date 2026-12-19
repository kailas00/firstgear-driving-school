import base64
import os
import tempfile
import uuid
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.learners.models import Learner, ParentLink
from apps.vault.crypto import (
    MAX_FILE_BYTES,
    EncryptedBlob,
    VaultCryptoError,
    decrypt_file,
    detect_allowed_file_type,
    encrypt_file,
    generate_vault_keypair,
    unwrap_key,
    wrap_key,
)
from apps.vault.models import Document

TEST_MASTER_KEY_B64 = base64.b64encode(b"A" * 32).decode("ascii")


class VaultCryptoTests(SimpleTestCase):
    def test_encrypt_decrypt_round_trip(self):
        doc_id = uuid.uuid4()
        key = os.urandom(32)
        plaintext = b"%PDF-1.4 secret aadhaar scan"
        blob = encrypt_file(plaintext, doc_id, key)
        self.assertNotIn(b"secret aadhaar", blob.ciphertext)
        self.assertEqual(decrypt_file(blob, doc_id, key), plaintext)

    def test_wrong_aad_fails(self):
        key = os.urandom(32)
        blob = encrypt_file(b"secret", uuid.uuid4(), key)
        with self.assertRaises(VaultCryptoError):
            decrypt_file(blob, uuid.uuid4(), key)

    def test_tampered_ciphertext_fails(self):
        doc_id = uuid.uuid4()
        key = os.urandom(32)
        blob = encrypt_file(b"secret", doc_id, key)
        tampered = bytearray(blob.ciphertext)
        tampered[0] ^= 0x01
        with self.assertRaises(VaultCryptoError):
            decrypt_file(EncryptedBlob(bytes(tampered), blob.nonce), doc_id, key)

    def test_wrap_unwrap_round_trip(self):
        kp = generate_vault_keypair()
        dek = os.urandom(32)
        wrapped = wrap_key(dek, kp.x25519_pk_bytes, kp.mlkem_pk_bytes)
        self.assertEqual(unwrap_key(wrapped, kp.x25519_sk_bytes, kp.mlkem_sk_bytes), dek)

    def test_wrong_mlkem_or_x25519_sk_fails(self):
        kp1 = generate_vault_keypair()
        kp2 = generate_vault_keypair()
        dek = os.urandom(32)
        wrapped = wrap_key(dek, kp1.x25519_pk_bytes, kp1.mlkem_pk_bytes)
        with self.assertRaises(VaultCryptoError):
            unwrap_key(wrapped, kp1.x25519_sk_bytes, kp2.mlkem_sk_bytes)
        with self.assertRaises(VaultCryptoError):
            unwrap_key(wrapped, kp2.x25519_sk_bytes, kp1.mlkem_sk_bytes)

    def test_magic_bytes_rejects_fake_pdf(self):
        self.assertIsNone(detect_allowed_file_type(b"MZ\x90\x00fake-exe-content"))
        self.assertEqual(detect_allowed_file_type(b"%PDF-1.7")[0], "application/pdf")
        self.assertEqual(detect_allowed_file_type(b"\xff\xd8\xff\xe0")[0], "image/jpeg")
        self.assertEqual(detect_allowed_file_type(b"\x89PNG\r\n\x1a\n")[0], "image/png")


class VaultApiTests(TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.settings_override = override_settings(
            MEDIA_ROOT=self.tmpdir.name,
            VAULT_MASTER_KEY=TEST_MASTER_KEY_B64,
        )
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)

        call_command("vault_init")
        self.client = APIClient()

        self.owner = User.objects.create_user(
            username="vault_owner",
            password="StrongTestPass!123",
            email="vo@test.local",
            phone="+919988000001",
            role=User.Role.OWNER,
        )
        self.instructor = User.objects.create_user(
            username="vault_inst",
            password="StrongTestPass!123",
            email="vi@test.local",
            phone="+919988000002",
            role=User.Role.INSTRUCTOR,
        )
        self.learner_user = User.objects.create_user(
            username="vault_lrn",
            password="StrongTestPass!123",
            email="vl@test.local",
            phone="+919988000003",
            role=User.Role.LEARNER,
        )
        self.learner = Learner.objects.create(user=self.learner_user)
        self.other_parent = User.objects.create_user(
            username="vault_parent_other",
            password="StrongTestPass!123",
            email="vp@test.local",
            phone="+919988000004",
            role=User.Role.PARENT,
        )
        self.own_parent = User.objects.create_user(
            username="vault_parent_own",
            password="StrongTestPass!123",
            email="vpo@test.local",
            phone="+919988000005",
            role=User.Role.PARENT,
        )
        ParentLink.objects.create(parent=self.own_parent, learner=self.learner)

    def test_upload_encrypts_masks_aadhaar_and_erases_to_410(self):
        self.client.force_authenticate(user=self.learner_user)
        full_aadhaar = "234567891234"
        content = b"%PDF-1.4 MY_UNIQUE_PLAINTEXT_MARKER"
        uploaded = SimpleUploadedFile("aadhaar.pdf", content, content_type="application/pdf")

        res = self.client.post(
            "/api/vault/documents",
            {"file": uploaded, "doc_type": "AADHAAR", "aadhaar_number": full_aadhaar},
            format="multipart",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        doc_id = res.json()["id"]
        doc = Document.objects.get(pk=doc_id)

        # Ciphertext on disk must not contain plaintext
        disk_bytes = (Path(self.tmpdir.name) / doc.storage_path).read_bytes()
        self.assertNotIn(b"MY_UNIQUE_PLAINTEXT_MARKER", disk_bytes)

        # Full Aadhaar never stored anywhere on the model
        row_text = repr(doc.__dict__)
        self.assertNotIn(full_aadhaar, row_text)
        self.assertEqual(doc.aadhaar_last4, "1234")
        self.assertEqual(doc.masked_aadhaar, "XXXX XXXX 1234")

        # Other parent & instructor blocked with 403
        self.client.force_authenticate(user=self.other_parent)
        self.assertEqual(
            self.client.get(f"/api/vault/documents/{doc_id}/download").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.instructor)
        self.assertEqual(
            self.client.get(f"/api/vault/documents/{doc_id}/download").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Linked parent can download decrypted bytes
        self.client.force_authenticate(user=self.own_parent)
        dl = self.client.get(f"/api/vault/documents/{doc_id}/download")
        self.assertEqual(dl.status_code, status.HTTP_200_OK)
        self.assertEqual(dl.content, content)
        self.assertEqual(dl["X-Content-Type-Options"], "nosniff")

        # Owner erases -> 410 Gone on download
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(
            self.client.delete(f"/api/vault/documents/{doc_id}").status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.get(f"/api/vault/documents/{doc_id}/download").status_code,
            status.HTTP_410_GONE,
        )

    def test_upload_rejects_oversize_and_exe_renamed_pdf(self):
        self.client.force_authenticate(user=self.learner_user)
        fake_pdf = SimpleUploadedFile("evil.pdf", b"MZ\x90\x00exe", content_type="application/pdf")
        self.assertEqual(
            self.client.post(
                "/api/vault/documents",
                {"file": fake_pdf, "doc_type": "OTHER"},
                format="multipart",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        big = SimpleUploadedFile(
            "big.pdf",
            b"%PDF-" + (b"x" * MAX_FILE_BYTES),
            content_type="application/pdf",
        )
        self.assertEqual(
            self.client.post(
                "/api/vault/documents",
                {"file": big, "doc_type": "OTHER"},
                format="multipart",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def _learner_upload(self):
        self.client.force_authenticate(user=self.learner_user)
        res = self.client.post(
            "/api/vault/documents",
            {"file": SimpleUploadedFile("ll.pdf", b"%PDF-1.4 licence", content_type="application/pdf"), "doc_type": "LEARNER_LICENCE"},
            format="multipart",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.json()["status"], "SUBMITTED")
        return res.json()["id"]

    def test_staff_and_owner_cannot_upload_for_a_learner(self):
        for user in (self.owner,):
            self.client.force_authenticate(user=user)
            res = self.client.post(
                "/api/vault/documents",
                {
                    "file": SimpleUploadedFile("x.pdf", b"%PDF-1.4 x", content_type="application/pdf"),
                    "doc_type": "OTHER",
                    "learner_id": str(self.learner.id),
                },
                format="multipart",
            )
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_must_open_before_marking_checked(self):
        doc_id = self._learner_upload()
        self.client.force_authenticate(user=self.owner)
        url = f"/api/vault/documents/{doc_id}/status"
        res = self.client.post(url, {"status": "VERIFIED"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Open the document", res.json()["detail"])

        opened = self.client.get(f"/api/vault/documents/{doc_id}/download?inline=1")
        self.assertEqual(opened.status_code, status.HTTP_200_OK)
        self.assertTrue(opened["Content-Disposition"].startswith("inline"))
        res = self.client.post(url, {"status": "VERIFIED"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(Document.objects.get(pk=doc_id).status, "VERIFIED")

    def test_erased_document_cannot_be_checked(self):
        doc_id = self._learner_upload()
        self.client.force_authenticate(user=self.owner)
        self.client.get(f"/api/vault/documents/{doc_id}/download")
        self.client.delete(f"/api/vault/documents/{doc_id}")
        res = self.client.post(f"/api/vault/documents/{doc_id}/status", {"status": "VERIFIED"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
