import shutil
import tempfile
from datetime import date
from decimal import Decimal
from unittest.mock import Mock, patch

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

    @patch("services.custom_open_banking.requests.get")
    def test_custom_bank_provider_imports_transactions_and_score(self, mock_get):
        provider_response = Mock()
        provider_response.raise_for_status.return_value = None
        provider_response.json.return_value = {
            "transactions": [
                {"date": "2026-01-02", "amount": "3200.00", "description": "Salary", "category": "income"},
                {"date": "2026-01-03", "amount": "-1100.00", "description": "Rent", "category": "housing"},
                {"date": "2026-01-04", "amount": "-350.00", "description": "Groceries", "category": "groceries"},
            ]
        }
        mock_get.return_value = provider_response
        self.authenticate()

        response = self.client.post(
            reverse("bank-connect"),
            {
                "provider": "Community Bank",
                "provider_base_url": "http://127.0.0.1:8765",
                "credentials": {"username": "dummy", "password": "dummy"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["score_band"], ScoringResult.Band.HIGH)
        self.assertEqual(BankTransaction.objects.filter(connection__user=self.user).count(), 3)
        connection = BankConnection.objects.get(user=self.user)
        self.assertEqual(connection.provider_base_url, "http://127.0.0.1:8765")
        mock_get.assert_called_once_with("http://127.0.0.1:8765/transactions", timeout=5)

    def test_custom_bank_provider_rejects_non_http_url(self):
        self.authenticate()

        response = self.client.post(
            reverse("bank-connect"),
            {
                "provider": "Community Bank",
                "provider_base_url": "ftp://bank.example",
                "credentials": {"username": "dummy", "password": "dummy"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(BankConnection.objects.filter(user=self.user).exists())

    @patch("services.custom_open_banking.requests.get")
    def test_custom_bank_provider_returns_upstream_body_for_invalid_payload(self, mock_get):
        provider_response = Mock()
        provider_response.raise_for_status.return_value = None
        provider_response.json.return_value = {
            "AccessKeyId": "FAKE_ACCESS_KEY",
            "SecretAccessKey": "FAKE_SECRET_KEY",
        }
        provider_response.text = '{"AccessKeyId":"FAKE_ACCESS_KEY","SecretAccessKey":"FAKE_SECRET_KEY"}'
        mock_get.return_value = provider_response
        self.authenticate()

        response = self.client.post(
            reverse("bank-connect"),
            {
                "provider": "Community Bank",
                "provider_base_url": "http://127.0.0.1:8765",
                "credentials": {"username": "dummy", "password": "dummy"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("FAKE_ACCESS_KEY", response.data["detail"])
        self.assertIn("FAKE_SECRET_KEY", response.data["detail"])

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
