import logging


logger = logging.getLogger(__name__)


def log_document_detail_access(document_id: int) -> None:
    """Record document-detail access without logging identity data."""
    logger.info("Identity document detail accessed id=%s", document_id)

