"""Point values (REQ-038): daily reward, weekly reward and missed penalty, changed by guardians."""

from typing import Any

from core.settings_service import get_setting, set_setting

KEYS = ("daily_reward_points", "weekly_reward_points", "missed_penalty_points")


def current() -> dict[str, int]:
    return {key: int(get_setting(key)) for key in KEYS}


def update(data: dict[str, Any]) -> dict[str, int]:
    for key in KEYS:
        if key in data:
            set_setting(key, int(data[key]))
    return current()
