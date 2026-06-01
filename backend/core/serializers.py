from urllib.parse import urlparse

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .file_validation import validate_identity_document_file
from .models import BankTransaction, IdentityDocument, KycApplication, ScoringResult, User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ["email", "password"]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class KycApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = KycApplication
        fields = ["status", "rejection_reason", "created_at", "updated_at"]
        read_only_fields = fields


class MeSerializer(serializers.ModelSerializer):
    kyc_application = KycApplicationSerializer(read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "kyc_application"]
        read_only_fields = fields


class IdentityDocumentUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = IdentityDocument
        fields = ["doc_type", "file"]

    def validate_file(self, upload):
        return validate_identity_document_file(upload)


class IdentityDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = IdentityDocument
        fields = [
            "id",
            "doc_type",
            "full_name",
            "date_of_birth",
            "document_number",
            "expiry_date",
            "ocr_status",
            "uploaded_at",
        ]
        read_only_fields = fields


class BankConnectSerializer(serializers.Serializer):
    provider = serializers.CharField(max_length=100)
    provider_base_url = serializers.URLField(required=False, allow_blank=True)
    credentials = serializers.JSONField(write_only=True)

    def validate_provider(self, provider):
        if not provider.strip():
            raise serializers.ValidationError("Provider is required.")
        return provider.strip()

    def validate_credentials(self, credentials):
        if not isinstance(credentials, dict) or not credentials:
            raise serializers.ValidationError("Dummy credentials must be a non-empty object.")
        return credentials

    def validate_provider_base_url(self, provider_base_url):
        if not provider_base_url:
            return ""
        parsed = urlparse(provider_base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise serializers.ValidationError("Enter an HTTP or HTTPS provider URL.")
        return provider_base_url.rstrip("/")


class BankTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankTransaction
        fields = ["id", "date", "amount", "description", "category"]
        read_only_fields = fields


class ScoringResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScoringResult
        fields = ["monthly_income", "monthly_outflow", "score", "score_band", "computed_at"]
        read_only_fields = fields
