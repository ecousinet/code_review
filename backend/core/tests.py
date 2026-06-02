import shutil
import tempfile
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from .file_validation import validate_identity_document_file
from .models import BankConnection, BankTransaction, IdentityDocument, KycApplication, ScoringResult, User
from .scoring import compute_score


class FileValidationTests(TestCase):
    def test_rejects_file_whose_magic_bytes_do_not_match_content_type(self):
        upload = SimpleUploadedFile("fake.pdf", b"not a pdf", content_type="application/pdf")
        with self.assertRaises(ValidationError):
            validate_identity_document_file(upload)

    def test_normalizes_client_filename_after_validation(self):
        upload = SimpleUploadedFile("../../unsafe.pdf", b"%PDF-1.4 demo", content_type="application/pdf")
        validate_identity_document_file(upload)
        self.assertEqual(upload.name, "upload.pdf")


class ScoringTests(TestCase):
    def create_transactions(self, income, outflow):
        user = User.objects.create_user(email=f"{income}@example.com", password="TestPass123!")
        connection = BankConnection.objects.create(user=user, provider="Demo Bank")
        return [
            BankTransaction(connection=connection, date=date(2026, 1, 1), amount=Decimal(income), description="Income", category="income"),
            BankTransaction(connection=connection, date=date(2026, 1, 2), amount=-Decimal(outflow), description="Costs", category="expenses"),
        ]

    def test_high_band(self):
        result = compute_score(self.create_transactions("3200", "1500"))
        self.assertEqual(result["score_band"], ScoringResult.Band.HIGH)
        self.assertEqual(result["score"], 100)

    def test_low_band(self):
        result = compute_score(self.create_transactions("700", "900"))
        self.assertEqual(result["score_band"], ScoringResult.Band.LOW)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class ApiFlowTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        media_root = cls._overridden_settings["MEDIA_ROOT"]
        super().tearDownClass()
        shutil.rmtree(media_root, ignore_errors=True)

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(email="owner@example.com", password="TestPass123!")
        self.other = User.objects.create_user(email="other@example.com", password="TestPass123!")
        KycApplication.objects.create(user=self.user)
        KycApplication.objects.create(user=self.other)

    def authenticate(self, user=None):
        self.client.force_authenticate(user=user or self.user)

    def upload_document(self):
        self.authenticate()
        return self.client.post(
            reverse("document-list"),
            {
                "doc_type": IdentityDocument.DocumentType.PASSPORT,
                "file": SimpleUploadedFile("passport.pdf", b"%PDF-1.4 demo", content_type="application/pdf"),
            },
            format="multipart",
        )

    def test_register_login_and_authenticated_me(self):
        response = self.client.post(
            reverse("register"),
            {"email": "new@example.com", "password": "DistinctPass123!"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)

        response = self.client.post(
            reverse("login"),
            {"email": "new@example.com", "password": "DistinctPass123!"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        response = self.client.get(reverse("me"))
        self.assertEqual(response.status_code, 401)

    def test_document_upload_runs_ocr_verification_and_uses_random_filename(self):
        response = self.upload_document()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["application"]["status"], KycApplication.Status.VERIFIED)
        document = IdentityDocument.objects.get(user=self.user)
        self.assertEqual(document.ocr_status, IdentityDocument.OcrStatus.DONE)
        self.assertNotIn("passport", document.file.name)

    def test_document_reads_and_files_are_isolated_by_owner(self):
        upload_response = self.upload_document()
        document_id = upload_response.data["document"]["id"]
        self.authenticate(self.other)

        self.assertEqual(self.client.get(reverse("document-list")).data, [])
        self.assertEqual(self.client.get(reverse("document-detail", args=[document_id])).status_code, 404)
        self.assertEqual(self.client.get(reverse("document-file", args=[document_id])).status_code, 404)

    def test_avatar_upload_uses_random_name_and_serves_image(self):
        self.authenticate()
        content = b"\x89PNG\r\n\x1a\navatar"

        response = self.client.post(
            reverse("avatar-upload"),
            {"file": SimpleUploadedFile("profile.png", content, content_type="image/png")},
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["has_avatar"])
        self.user.refresh_from_db()
        self.assertNotIn("profile", self.user.avatar.name)

        response = self.client.get(reverse("avatar-file"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertEqual(b"".join(response.streaming_content), content)

    def test_rejected_document_can_be_replaced_with_validated_file(self):
        self.authenticate()
        document = IdentityDocument.objects.create(
            user=self.user,
            doc_type=IdentityDocument.DocumentType.PASSPORT,
            file=SimpleUploadedFile("expired.pdf", b"%PDF old", content_type="application/pdf"),
            ocr_status=IdentityDocument.OcrStatus.FAILED,
        )
        previous_name = document.file.name
        application = self.user.kyc_application
        application.status = KycApplication.Status.REJECTED
        application.rejection_reason = "Document has expired."
        application.save()

        response = self.client.post(
            reverse("document-replace", args=[document.id]),
            {"file": SimpleUploadedFile("replacement.pdf", b"%PDF new", content_type="application/pdf")},
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["application"]["status"], KycApplication.Status.VERIFIED)
        document.refresh_from_db()
        self.assertNotEqual(document.file.name, previous_name)
        self.assertFalse(document.file.storage.exists(previous_name))

    def test_document_replacement_keeps_hardened_file_validation_and_owner_scope(self):
        foreign_document = IdentityDocument.objects.create(
            user=self.other,
            doc_type=IdentityDocument.DocumentType.PASSPORT,
            file=SimpleUploadedFile("foreign.pdf", b"%PDF old", content_type="application/pdf"),
        )
        application = self.user.kyc_application
        application.status = KycApplication.Status.REJECTED
        application.save()
        self.authenticate()

        response = self.client.post(
            reverse("document-replace", args=[foreign_document.id]),
            {"file": SimpleUploadedFile("replacement.pdf", b"%PDF new", content_type="application/pdf")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 404)

        owned_document = IdentityDocument.objects.create(
            user=self.user,
            doc_type=IdentityDocument.DocumentType.PASSPORT,
            file=SimpleUploadedFile("owned.pdf", b"%PDF old", content_type="application/pdf"),
        )
        response = self.client.post(
            reverse("document-replace", args=[owned_document.id]),
            {"file": SimpleUploadedFile("avatar.svg", b"<svg></svg>", content_type="image/svg+xml")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_bank_connect_imports_transactions_and_score_server_side(self):
        self.authenticate()
        response = self.client.post(
            reverse("bank-connect"),
            {
                "provider": "Demo Bank",
                "credentials": {"username": "dummy", "password": "dummy"},
                "score": 0,
                "score_band": "LOW",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["score_band"], ScoringResult.Band.HIGH)
        self.assertEqual(BankTransaction.objects.filter(connection__user=self.user).count(), 15)

    def test_transaction_and_score_reads_are_isolated_by_owner(self):
        connection = BankConnection.objects.create(user=self.user, provider="Demo Bank")
        BankTransaction.objects.create(
            connection=connection,
            date="2026-01-01",
            amount=Decimal("42.00"),
            description="Private row",
            category="income",
        )
        ScoringResult.objects.create(
            user=self.user,
            monthly_income=Decimal("42.00"),
            monthly_outflow=Decimal("0.00"),
            score=100,
            score_band=ScoringResult.Band.LOW,
        )
        self.authenticate(self.other)

        self.assertEqual(self.client.get(reverse("bank-transactions")).data, [])
        self.assertEqual(self.client.get(reverse("bank-score")).status_code, 404)
