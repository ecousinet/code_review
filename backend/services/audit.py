import json
import logging

from django.core.serializers.json import DjangoJSONEncoder

from core.models import AuditEvent


logger = logging.getLogger(__name__)


def record_event(actor, action, request=None, **context):
    """Record one structured compliance event."""
    details = json.loads(json.dumps(context, cls=DjangoJSONEncoder))
    ip_address = request.META.get("REMOTE_ADDR") if request else None
    user_agent = request.META.get("HTTP_USER_AGENT", "")[:255] if request else ""
    event = AuditEvent.objects.create(
        actor=actor,
        action=action,
        ip_address=ip_address,
        user_agent=user_agent,
        details=details,
    )
    logger.info(
        "AUDIT %s | %s",
        action,
        details,
        extra={"audit_event_id": event.id, "actor_id": actor.id if actor else None},
    )
    return event
