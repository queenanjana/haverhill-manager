"""Household settings with defaults (the `settings` table holds only values an admin changed)."""

from typing import Any

from core.models import Setting

DEFAULTS: dict[str, Any] = {
    "household_name": "Haverhill",
    "household_timezone": "America/Edmonton",
    "trusted_device_days": 30,
    "default_channels": ["email"],
    "backup_time": "03:00",
    "daily_reward_points": 10,
    "weekly_reward_points": 20,
    "missed_penalty_points": 5,
}
MAX_TRUSTED_DEVICE_DAYS = 30


def get_setting(key: str) -> Any:
    row = Setting.objects.filter(key=key).first()
    return row.value if row is not None else DEFAULTS.get(key)


def set_setting(key: str, value: Any) -> None:
    Setting.objects.update_or_create(key=key, defaults={"value": value})


def trusted_device_days() -> int:
    """REQ-004: admin-configurable, never more than 30; 0 turns trusted devices off."""
    days = int(get_setting("trusted_device_days") or 0)
    return max(0, min(days, MAX_TRUSTED_DEVICE_DAYS))
