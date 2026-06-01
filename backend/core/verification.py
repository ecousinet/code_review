from django.utils import timezone

from .models import IdentityDocument, KycApplication


def verify_application(application, document):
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
    return application

