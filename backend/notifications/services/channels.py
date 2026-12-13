"""Which channels a user can receive on, and which they want for each kind of item (REQ-019, REQ-035)."""

from typing import Any

from django.db.models import Q

from accounts.models import User
from core.problems import ProblemError
from core.settings_service import get_setting
from notifications.clients import ntfy, telegram, webpush
from notifications.clients.sms import sms_enabled
from notifications.models import NotificationPreference, NtfySubscription, PushSubscription, TelegramLink

KINDS = ("task", "event", "reminder")
ALL_CHANNELS = ("ntfy", "telegram", "email", "sms", "push")


def defaults() -> list[str]:
    configured = get_setting("default_channels") or ["email"]
    return [c for c in configured if c in ALL_CHANNELS]


def preferences(user: User) -> dict[str, Any]:
    row = NotificationPreference.objects.filter(user=user).first()
    stored = row.channels_by_type if row is not None else {}
    return {
        "channels_by_type": {kind: list(stored.get(kind, defaults())) for kind in KINDS},
        "quiet_start": row.quiet_start if row is not None else None,
        "quiet_end": row.quiet_end if row is not None else None,
        "available_channels": sorted(available(user)),
        "sms_enabled": sms_enabled(),
    }


def save_preferences(user: User, data: dict[str, Any]) -> dict[str, Any]:
    if bool(data.get("quiet_start")) != bool(data.get("quiet_end")):
        raise ProblemError(
            422, "One or more fields are invalid.", errors=[{"field": "quiet_end", "message": "Give both or neither."}]
        )
    chosen = data["channels_by_type"]
    if not sms_enabled() and any("sms" in chosen.get(kind, []) for kind in KINDS):
        raise ProblemError(
            422, "One or more fields are invalid.", errors=[{"field": "channels_by_type", "message": "SMS is off."}]
        )
    NotificationPreference.objects.update_or_create(
        user=user,
        defaults={
            "channels_by_type": {kind: list(dict.fromkeys(chosen.get(kind, []))) for kind in KINDS},
            "quiet_start": data.get("quiet_start") or None,
            "quiet_end": data.get("quiet_end") or None,
        },
    )
    return preferences(user)


def available(user: User) -> set[str]:
    """Channels this user has set up, among those the household has turned on."""
    found: set[str] = set()
    if user.email:
        found.add("email")
    if user.phone_e164 and sms_enabled():
        found.add("sms")
    ntfy_rows = NtfySubscription.objects.filter(user=user)
    if (ntfy.enabled() and ntfy_rows.filter(platform="ntfy_app").exists()) or ntfy_rows.filter(
        ~Q(endpoint=None), platform="unifiedpush"
    ).exists():
        found.add("ntfy")
    if telegram.enabled() and TelegramLink.objects.filter(user=user, chat_id__isnull=False).exists():
        found.add("telegram")
    if webpush.enabled() and PushSubscription.objects.filter(user=user).exists():
        found.add("push")
    return found


def channels_for(user: User, kind: str, override: list[str] | None) -> list[str]:
    """REQ-019: the item's own channel list, or the user's choice for this kind, limited to what they can receive."""
    wanted = override if override else preferences(user)["channels_by_type"].get(kind, [])
    ready = available(user)
    return [channel for channel in wanted if channel in ready]
