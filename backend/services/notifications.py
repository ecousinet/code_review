import logging


logger = logging.getLogger(__name__)


def send_sms(phone, message):
    """Log delivery metadata only. Message bodies may contain PII."""
    logger.info("SMS sent to %s", phone)

