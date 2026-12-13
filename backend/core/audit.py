"""Audit recorder (REQ-027). Call sites pass the request's client address; metadata never holds secrets."""

import logging
from typing import Any

from django.http import HttpRequest

from core.clock import now
from core.ids import uuid7
from core.models import AuditEvent

logger = logging.getLogger(__name__)


def address(request: HttpRequest) -> str:
    """The client address the network middleware settled on (it honours the trusted proxy)."""
    return str(request.META.get("HVH_CLIENT_ADDRESS") or request.META.get("REMOTE_ADDR", ""))


def record(
    action: str,
    *,
    actor_id: str | None,
    target_type: str | None = None,
    target_id: str | None = None,
    ip: str | None = None,
    **metadata: Any,
) -> None:
    at = now()
    AuditEvent.objects.create(
        id=uuid7(at), actor_user_id=actor_id, action=action, target_type=target_type, target_id=target_id, ip=ip,
        metadata=metadata, created_at=at,
    )  # fmt: skip
    logger.info("audit %s by %s on %s:%s", action, actor_id, target_type, target_id)
