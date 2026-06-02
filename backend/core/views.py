import logging

from django.db import transaction
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, serializers, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.views import TokenObtainPairView

from services.audit import record_event
from services.ocr import extract_document_data
from services.open_banking import fetch_transactions

from .models import (
    AuditEvent,
    BankConnection,
    BankTransaction,
    IdentityDocument,
    KycApplication,
    ScoringResult,
    User,
)
from .permissions import IsOwner, owned_queryset
from .scoring import compute_score
from .serializers import (
    AuditEventSerializer,
    BankConnectSerializer,
    BankTransactionSerializer,
    IdentityDocumentSerializer,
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


class AuditedTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == status.HTTP_200_OK:
            token = AccessToken(response.data["access"])
            actor = User.objects.get(pk=token["user_id"])
            record_event(
                actor,
                AuditEvent.Action.LOGIN,
                request=request,
                access_token=response.data["access"],
            )
        return response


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
        verify_application(application, document, request=request)
        record_event(
            request.user,
            AuditEvent.Action.DOCUMENT_UPLOAD,
            request=request,
            document_id=document.id,
            full_name=document.full_name,
            date_of_birth=document.date_of_birth,
            document_number=document.document_number,
        )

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


class AuditEventListView(generics.ListAPIView):
    serializer_class = AuditEventSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        return AuditEvent.objects.order_by("-created_at", "-id")[:100]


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
        record_event(
            request.user,
            AuditEvent.Action.BANK_CONNECT,
            request=request,
            connection_id=connection.id,
            provider=provider,
            credentials=credentials,
        )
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
