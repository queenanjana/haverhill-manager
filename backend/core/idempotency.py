"""Idempotency-Key for POSTs that send messages (spec API conventions): a repeat returns the first response."""

from collections.abc import Callable
from datetime import timedelta
from functools import wraps
from typing import Any

from django.db import IntegrityError, transaction
from rest_framework.request import Request
from rest_framework.response import Response

from core.clock import now
from core.models import IdempotencyRecord

KEEP_FOR = timedelta(hours=24)
HEADER = "Idempotency-Key"

type Handler = Callable[..., Response]


def idempotent(handler: Handler) -> Handler:
    @wraps(handler)
    def wrapper(view: Any, request: Request, *args: Any, **kwargs: Any) -> Response:
        key = request.headers.get(HEADER, "").strip()[:200]
        if not key:
            return handler(view, request, *args, **kwargs)
        user_id = str(getattr(request.user, "pk", "") or "")
        scope = {"key": key, "user_id": user_id, "path": request.path}
        current = now()
        IdempotencyRecord.objects.filter(created_at__lt=current - KEEP_FOR).delete()
        earlier = IdempotencyRecord.objects.filter(**scope).first()
        if earlier is not None:
            return Response(earlier.body, status=earlier.status, headers=earlier.headers)
        response = handler(view, request, *args, **kwargs)
        if 200 <= response.status_code < 300:
            headers = {name: response[name] for name in ("Location",) if response.has_header(name)}
            try:
                with transaction.atomic():
                    IdempotencyRecord.objects.create(
                        **scope, status=response.status_code, body=response.data, headers=headers, created_at=current
                    )
            except IntegrityError:
                pass  # a concurrent repeat stored it first; both callers got the same outcome
        return response

    return wrapper
