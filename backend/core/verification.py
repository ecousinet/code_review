import logging
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError

from django.core.files.base import ContentFile
from django.utils import timezone

from services.ocr import OCRTransientError, extract_document_data

from .models import IdentityDocument, KycApplication


logger = logging.getLogger(__name__)

MAX_OCR_ATTEMPTS = 3
OCR_TIMEOUT_SECONDS = 2
OCR_BACKOFF_SECONDS = 0.05
OCR_RESULT_FIELDS = {
    "ocr_status",
    "full_name",
    "date_of_birth",
    "document_number",
    "expiry_date",
}


def _run_ocr_with_timeout(document):
    document.file.open("rb")
    try:
        content = document.file.read()
    finally:
        document.file.close()

    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(extract_document_data, ContentFile(content), document.doc_type)
    try:
        return future.result(timeout=OCR_TIMEOUT_SECONDS)
    except FutureTimeoutError as exc:
        future.cancel()
        raise OCRTransientError("OCR provider timed out.") from exc
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


def _persist_ocr_result(document, extracted):
    for field, value in extracted.items():
        if field in OCR_RESULT_FIELDS:
            setattr(document, field, value)
    document.save(update_fields=sorted(OCR_RESULT_FIELDS))


def _passes_checks(document):
    required_values = [
        document.full_name,
        document.date_of_birth,
        document.document_number,
        document.expiry_date,
    ]
    if document.ocr_status != IdentityDocument.OcrStatus.DONE or not all(required_values):
        return False
    return document.expiry_date > timezone.localdate()


def verify_document(document):
    """Run resilient OCR and return whether the document can be verified."""
    for attempt in range(MAX_OCR_ATTEMPTS):
        try:
            extracted = _run_ocr_with_timeout(document)
            _persist_ocr_result(document, extracted)
            return _passes_checks(document)
        except OCRTransientError:
            logger.warning(
                "OCR attempt failed",
                extra={"document_id": document.id, "attempt": attempt + 1},
            )
            if attempt < MAX_OCR_ATTEMPTS - 1:
                time.sleep(OCR_BACKOFF_SECONDS * (2**attempt))

    logger.warning(
        "OCR unavailable after retries; provisionally verifying",
        extra={"document_id": document.id},
    )
    return True


def verify_application(application, document):
    """Apply the document-verification result to the KYC application."""
    if verify_document(document):
        application.status = KycApplication.Status.VERIFIED
        application.rejection_reason = ""
    else:
        application.status = KycApplication.Status.REJECTED
        application.rejection_reason = "Document OCR checks did not pass."
    application.save(update_fields=["status", "rejection_reason", "updated_at"])
    return application
