import hashlib
from datetime import date

from dateutil.relativedelta import relativedelta


class OCRTransientError(Exception):
    """Raised when the OCR provider is temporarily unavailable."""


def extract_document_data(file, doc_type):
    """Return stable fake OCR output derived from the document bytes."""
    file.seek(0)
    content = file.read()
    file.seek(0)
    if not content:
        return {"ocr_status": "FAILED"}
    if b"OCR-TRANSIENT-FAIL" in content:
        raise OCRTransientError("OCR provider is temporarily unavailable.")

    digest = hashlib.sha256(content).hexdigest().upper()
    birth_year = 1970 + int(digest[0:2], 16) % 30
    birth_month = 1 + int(digest[2:4], 16) % 12
    birth_day = 1 + int(digest[4:6], 16) % 28
    return {
        "ocr_status": "DONE",
        "full_name": f"Demo Customer {digest[:6]}",
        "date_of_birth": date(birth_year, birth_month, birth_day),
        "document_number": f"{doc_type[:3]}-{digest[6:16]}",
        "expiry_date": date.today() + relativedelta(years=5),
    }
