import logging
from pathlib import Path
from uuid import uuid4

from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, serializers, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from services.ocr import extract_document_data
from services.open_banking import fetch_transactions

from .models import BankConnection, BankTransaction, IdentityDocument, KycApplication, ScoringResult
from .permissions import IsOwner, owned_queryset
from .scoring import compute_score
from .serializers import (
    AvatarUploadSerializer,
    BankConnectSerializer,
    BankTransactionSerializer,
    IdentityDocumentSerializer,
    IdentityDocumentReplacementSerializer,
    IdentityDocumentUploadSerializer,
    KycApplicationSerializer,
    MeSerializer,
    RegisterSerializer,
    ScoringResultSerializer,
)
from .verification import verify_application


logger = logging.getLogger(__name__)


def current_application(user):
    application, _ = KycApplication.objects.get_or_create(user=user)
    return application


def process_document_ocr(application, document):
    try:
        document.file.open("rb")
        extracted = extract_document_data(document.file, document.doc_type)
    except Exception:
        logger.exception("Dummy OCR failed for document id=%s", document.id)
        extracted = {"ocr_status": IdentityDocument.OcrStatus.FAILED}
    finally:
        document.file.close()

    allowed_fields = {
        "ocr_status",
        "full_name",
        "date_of_birth",
        "document_number",
        "expiry_date",
    }
    for field, value in extracted.items():
        if field in allowed_fields:
            setattr(document, field, value)
    document.save(update_fields=sorted(allowed_fields))
    verify_application(application, document)


class RegisterView(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer

    def perform_create(self, serializer):
        user = serializer.save()
        KycApplication.objects.create(user=user)


class MeView(APIView):
    def get(self, request):
        current_application(request.user)
        return Response(MeSerializer(request.user).data)


class AvatarUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = AvatarUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        upload = serializer.validated_data["file"]
        suffix = Path(upload.name).suffix.lower()
        upload.name = f"{uuid4().hex}{suffix}"

        user = request.user
        if user.avatar:
            user.avatar.delete(save=False)
        user.avatar = upload
        user.avatar_content_type = upload.content_type
        user.save(update_fields=["avatar", "avatar_content_type"])
        return Response(MeSerializer(user).data)


class AvatarFileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not request.user.avatar:
            raise Http404
        request.user.avatar.open("rb")
        return FileResponse(
            request.user.avatar,
            content_type=request.user.avatar_content_type,
        )


class DocumentListCreateView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        documents = owned_queryset(IdentityDocument.objects.all(), request.user).order_by("-uploaded_at")
        return Response(IdentityDocumentSerializer(documents, many=True).data)

    @transaction.atomic
    def post(self, request):
        serializer = IdentityDocumentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = current_application(request.user)
        application.status = KycApplication.Status.DOCUMENT_UPLOADED
        application.rejection_reason = ""
        application.save(update_fields=["status", "rejection_reason", "updated_at"])

        document = serializer.save(user=request.user)
        process_document_ocr(application, document)

        return Response(
            {
                "document": IdentityDocumentSerializer(document).data,
                "application": KycApplicationSerializer(application).data,
            },
            status=status.HTTP_201_CREATED,
        )


class DocumentDetailView(generics.RetrieveAPIView):
    serializer_class = IdentityDocumentSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        return owned_queryset(IdentityDocument.objects.all(), self.request.user)


class DocumentReplaceView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @transaction.atomic
    def post(self, request, pk):
        documents = owned_queryset(IdentityDocument.objects.all(), request.user)
        document = get_object_or_404(documents, pk=pk)
        application = current_application(request.user)
        if application.status != KycApplication.Status.REJECTED:
            raise serializers.ValidationError(
                {"detail": "Only rejected documents can be replaced."}
            )

        serializer = IdentityDocumentReplacementSerializer(
            document,
            data=request.data,
        )
        serializer.is_valid(raise_exception=True)
        previous_storage = document.file.storage
        previous_name = document.file.name
        document = serializer.save(ocr_status=IdentityDocument.OcrStatus.PENDING)
        previous_storage.delete(previous_name)

        application.status = KycApplication.Status.DOCUMENT_UPLOADED
        application.rejection_reason = ""
        application.save(update_fields=["status", "rejection_reason", "updated_at"])
        process_document_ocr(application, document)
        return Response(
            {
                "document": IdentityDocumentSerializer(document).data,
                "application": KycApplicationSerializer(application).data,
            }
        )


class DocumentFileView(APIView):
    def get(self, request, pk):
        documents = owned_queryset(IdentityDocument.objects.all(), request.user)
        document = get_object_or_404(documents, pk=pk)
        document.file.open("rb")
        return FileResponse(
            document.file,
            as_attachment=True,
            filename=document.file.name.rsplit("/", 1)[-1],
        )


class KycApplicationView(APIView):
    def get(self, request):
        return Response(KycApplicationSerializer(current_application(request.user)).data)


class BankConnectView(APIView):
    @transaction.atomic
    def post(self, request):
        serializer = BankConnectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        provider = serializer.validated_data["provider"]
        credentials = serializer.validated_data["credentials"]
        try:
            imported = fetch_transactions(provider, credentials)
        except ValueError as exc:
            raise serializers.ValidationError({"detail": str(exc)}) from exc

        connection = BankConnection.objects.create(user=request.user, provider=provider)
        transactions = [
            BankTransaction(connection=connection, **transaction_data)
            for transaction_data in imported
        ]
        BankTransaction.objects.bulk_create(transactions)
        score = ScoringResult.objects.create(user=request.user, **compute_score(transactions))
        return Response(ScoringResultSerializer(score).data, status=status.HTTP_201_CREATED)


class BankTransactionListView(APIView):
    def get(self, request):
        transactions = owned_queryset(
            BankTransaction.objects.all(), request.user, owner_field="connection__user"
        ).order_by("-date", "-id")
        return Response(BankTransactionSerializer(transactions, many=True).data)


class ScoringResultView(APIView):
    def get(self, request):
        scores = owned_queryset(ScoringResult.objects.all(), request.user)
        score = get_object_or_404(scores.order_by("-computed_at", "-id"))
        return Response(ScoringResultSerializer(score).data)
