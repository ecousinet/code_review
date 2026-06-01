from pathlib import Path

from django.core.exceptions import ValidationError


MAX_IDENTITY_DOCUMENT_SIZE = 5 * 1024 * 1024
ALLOWED_DOCUMENT_TYPES = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "application/pdf": (b"%PDF",),
}
SAFE_SUFFIXES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "application/pdf": ".pdf",
}


def validate_identity_document_file(upload):
    """Validate size, claimed MIME type, and magic bytes in one place."""
    content_type = getattr(upload, "content_type", "")
    if content_type not in ALLOWED_DOCUMENT_TYPES:
        raise ValidationError("Only JPEG, PNG, and PDF documents are accepted.")
    if upload.size <= 0:
        raise ValidationError("The uploaded document is empty.")
    if upload.size > MAX_IDENTITY_DOCUMENT_SIZE:
        raise ValidationError("The uploaded document exceeds the 5 MB limit.")

    position = upload.tell()
    header = upload.read(16)
    upload.seek(position)
    if not any(header.startswith(signature) for signature in ALLOWED_DOCUMENT_TYPES[content_type]):
        raise ValidationError("The uploaded document does not match its declared type.")

    # The model upload path uses this normalized suffix, not the client filename.
    upload.name = f"upload{SAFE_SUFFIXES[content_type]}"
    return upload

