"""Browser push (REQ-020) through pywebpush with the household's VAPID keys."""

import json

from django.conf import settings
from pywebpush import WebPushException, webpush  # type: ignore[import-untyped]  # no stubs

from notifications.clients.errors import DeliveryError


class SubscriptionGone(DeliveryError):
    """The push service says the subscription no longer exists (404 or 410)."""


def enabled() -> bool:
    return bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)


def send(endpoint: str, p256dh: str, auth: str, title: str, message: str, click: str) -> str:
    try:
        response = webpush(
            subscription_info={"endpoint": endpoint, "keys": {"p256dh": p256dh, "auth": auth}},
            data=json.dumps({"title": title, "body": message, "url": click}),
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": settings.VAPID_SUBJECT},
            timeout=10,
            ttl=3600,
        )
    except WebPushException as exc:
        status = exc.response.status_code if exc.response is not None else 0
        if status in (404, 410):
            raise SubscriptionGone(f"Push subscription gone (HTTP {status})") from exc
        raise DeliveryError(
            f"Push service refused the message (HTTP {status})", retryable=status == 0 or status >= 500
        ) from exc
    except OSError as exc:
        raise DeliveryError(f"Push service unreachable: {type(exc).__name__}", retryable=True) from exc
    return str(getattr(response, "headers", {}).get("Location", "")) if response is not None else ""
