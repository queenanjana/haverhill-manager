"""ntfy (REQ-033): publish to a user's private topic on the self-hosted server, or to a UnifiedPush endpoint."""

from django.conf import settings

from notifications.clients.errors import DeliveryError
from notifications.clients.http import post


def enabled() -> bool:
    return bool(settings.NTFY_BASE_URL)


def subscribe_url(topic: str) -> str:
    return f"{settings.NTFY_BASE_URL}/{topic}"


def publish(topic: str, title: str, message: str, click: str, urgent: bool = False) -> str:
    headers = {"Authorization": f"Bearer {settings.NTFY_ADMIN_TOKEN}"} if settings.NTFY_ADMIN_TOKEN else {}
    body = {"topic": topic, "title": title, "message": message, "click": click, "priority": 5 if urgent else 3}
    response = post(settings.NTFY_INTERNAL_URL, "ntfy", attempts=1, headers=headers, json=body)
    if response.status_code >= 400:
        raise DeliveryError(
            f"ntfy refused the message (HTTP {response.status_code})", retryable=response.status_code >= 500
        )
    payload = response.json()
    return str(payload.get("id", "")) if isinstance(payload, dict) else ""


def push_unifiedpush(endpoint: str, title: str, message: str, click: str) -> str:
    """UnifiedPush: the Android app's distributor endpoint takes the raw message body."""
    import json

    if settings.NTFY_BASE_URL and endpoint.startswith(settings.NTFY_BASE_URL + "/"):
        endpoint = settings.NTFY_INTERNAL_URL + endpoint.removeprefix(settings.NTFY_BASE_URL)  # our own server
    response = post(
        endpoint, "UnifiedPush", attempts=1, content=json.dumps({"title": title, "message": message, "click": click})
    )
    if response.status_code >= 400:
        raise DeliveryError(
            f"UnifiedPush refused the message (HTTP {response.status_code})", retryable=response.status_code >= 500
        )
    return ""
