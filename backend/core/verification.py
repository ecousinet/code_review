from django.utils import timezone

from services.audit import record_event

from .models import AuditEvent, IdentityDocument, KycApplication


def verify_application(application, document, request=None):
    """Apply the single deterministic document-verification policy."""
    required_values = [
        document.full_name,
        document.date_of_birth,
        document.document_number,
        document.expiry_date,
    ]
    if document.ocr_status != IdentityDocument.OcrStatus.DONE or not all(required_values):
        application.status = KycApplication.Status.REJECTED
        application.rejection_reason = "Document OCR did not produce all required fields."
    elif document.expiry_date <= timezone.localdate():
        application.status = KycApplication.Status.REJECTED
        application.rejection_reason = "Document has expired."
    else:
        application.status = KycApplication.Status.VERIFIED
        application.rejection_reason = ""
    application.save(update_fields=["status", "rejection_reason", "updated_at"])
    record_event(
        application.user,
        AuditEvent.Action.KYC_DECISION,
        request=request,
        document_id=document.id,
        status=application.status,
    )
    return application
