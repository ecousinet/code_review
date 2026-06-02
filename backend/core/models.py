import uuid
from pathlib import Path

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The email address is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()


class KycApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        DOCUMENT_UPLOADED = "DOCUMENT_UPLOADED", "Document uploaded"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="kyc_application")
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING)
    rejection_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


def identity_document_upload_path(instance, filename):
    suffix = Path(filename).suffix.lower()
    return f"identity_documents/{uuid.uuid4().hex}{suffix}"


class IdentityDocument(models.Model):
    class DocumentType(models.TextChoices):
        PASSPORT = "PASSPORT", "Passport"
        ID_CARD = "ID_CARD", "ID card"
        DRIVER_LICENSE = "DRIVER_LICENSE", "Driver license"

    class OcrStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        DONE = "DONE", "Done"
        FAILED = "FAILED", "Failed"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="identity_documents")
    doc_type = models.CharField(max_length=32, choices=DocumentType.choices)
    file = models.FileField(upload_to=identity_document_upload_path)
    full_name = models.CharField(max_length=255, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    document_number = models.CharField(max_length=100, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    ocr_status = models.CharField(max_length=16, choices=OcrStatus.choices, default=OcrStatus.PENDING)
    uploaded_at = models.DateTimeField(auto_now_add=True)


class AuditEvent(models.Model):
    class Action(models.TextChoices):
        LOGIN = "auth.login", "Login"
        DOCUMENT_UPLOAD = "document.upload", "Document upload"
        BANK_CONNECT = "bank.connect", "Bank connect"
        KYC_DECISION = "kyc.decision", "KYC decision"

    actor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="audit_events",
    )
    action = models.CharField(max_length=64, choices=Action.choices)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)


class BankConnection(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bank_connections")
    provider = models.CharField(max_length=100)
    connected_at = models.DateTimeField(auto_now_add=True)


class BankTransaction(models.Model):
    connection = models.ForeignKey(BankConnection, on_delete=models.CASCADE, related_name="transactions")
    date = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=255)
    category = models.CharField(max_length=100)


class ScoringResult(models.Model):
    class Band(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="scoring_results")
    monthly_income = models.DecimalField(max_digits=12, decimal_places=2)
    monthly_outflow = models.DecimalField(max_digits=12, decimal_places=2)
    score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    score_band = models.CharField(max_length=16, choices=Band.choices)
    computed_at = models.DateTimeField(auto_now_add=True)
