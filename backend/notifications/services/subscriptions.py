"""ntfy topics and browser push subscriptions (REQ-020, REQ-033)."""

import secrets
from typing import Any

from accounts.models import User
from core.problems import ProblemError
from core.timefmt import utc_stamp
from notifications.clients import ntfy
from notifications.models import NtfySubscription, PushSubscription


def render_ntfy(row: NtfySubscription) -> dict[str, Any]:
    return {
        "id": row.pk,
        "platform": row.platform,
        "topic": row.topic,
        "subscribe_url": ntfy.subscribe_url(row.topic) if row.platform == "ntfy_app" else None,
        "endpoint": row.endpoint,
        "created_at": utc_stamp(row.created_at),
    }


def add_ntfy(user: User, platform: str, endpoint: str | None) -> NtfySubscription:
    """A private, unguessable topic per subscription (REQ-033)."""
    if platform == "ntfy_app":
        if not ntfy.enabled():
            raise ProblemError(409, "ntfy is not set up on this server.", slug="channel-off", title="Channel off")
        existing = NtfySubscription.objects.filter(user=user, platform="ntfy_app").first()
        if existing is not None:
            return existing
        endpoint = None
    elif not endpoint:
        raise ProblemError(
            422, "One or more fields are invalid.", errors=[{"field": "endpoint", "message": "Required."}]
        )
    topic = "hvh-" + secrets.token_hex(16)
    return NtfySubscription.objects.create(user=user, platform=platform, endpoint=endpoint, topic=topic)


def render_push(row: PushSubscription) -> dict[str, Any]:
    return {"id": row.pk, "platform": row.platform, "endpoint": row.endpoint, "created_at": utc_stamp(row.created_at)}


def add_push(user: User, data: dict[str, Any], user_agent: str) -> PushSubscription:
    row, _ = PushSubscription.objects.update_or_create(
        endpoint=data["endpoint"],
        defaults={
            "user": user,
            "p256dh": data["keys"]["p256dh"],
            "auth": data["keys"]["auth"],
            "platform": data.get("platform") or "web",
            "user_agent": user_agent[:300] or None,
        },
    )
    return row
