"""System settings (REQ-026, REQ-035). Secrets live only in the environment and are never returned; a changed
household time zone regenerates future pending occurrences; the SMS provider applies to the next message."""

from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.db import transaction
from django.http import HttpRequest
from scheduling.services.generation import regenerate_all

from accounts.models import User
from core import audit
from core.problems import ProblemError
from core.settings_service import MAX_TRUSTED_DEVICE_DAYS, get_setting, set_setting
from notifications.clients import ntfy, telegram, webpush

SMS_PROVIDERS = ("none", "twilio", "android_gateway")
EDITABLE = (
    "household_name",
    "household_timezone",
    "trusted_device_days",
    "sms_provider",
    "default_channels",
    "backup_time",
)


def _invalid(field: str, message: str) -> ProblemError:
    return ProblemError(422, "One or more fields are invalid.", errors=[{"field": field, "message": message}])


def _sms_configured(name: str) -> bool:
    if name == "twilio":
        return bool(settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_FROM_NUMBER)
    if name == "android_gateway":
        return bool(settings.SMS_GATEWAY_URL)
    return False


def _email_configured() -> bool:
    mailer: dict[str, Any] = settings.MAILERS["default"]
    backend, host = str(mailer.get("BACKEND", "")), str(mailer.get("OPTIONS", {}).get("host", "localhost"))
    return not backend.endswith("smtp.EmailBackend") or host != "localhost"


def current() -> dict[str, Any]:
    provider = str(get_setting("sms_provider") or settings.SMS_PROVIDER or "none")
    from_number = settings.TWILIO_FROM_NUMBER if provider == "twilio" else None
    return {
        "household_name": get_setting("household_name"),
        "household_timezone": get_setting("household_timezone"),
        "trusted_device_days": get_setting("trusted_device_days"),
        "sms_provider": provider,
        "default_channels": get_setting("default_channels"),
        "backup_time": get_setting("backup_time"),
        "email": {"configured": _email_configured(), "from_address": settings.DEFAULT_FROM_EMAIL},
        "sms": {
            "configured": _sms_configured(provider),
            "provider": provider,
            "from_number_hint": f"…{from_number[-4:]}" if from_number else None,
        },
        "telegram": {"configured": telegram.enabled(), "bot_username": settings.TELEGRAM_BOT_USERNAME or None},
        "ntfy": {"configured": ntfy.enabled()},
        "push": {"configured": webpush.enabled()},
        "allowed_networks": list(settings.ALLOWED_NETWORKS),
    }


def _validate(data: dict[str, Any]) -> None:
    if "household_timezone" in data:
        try:
            ZoneInfo(data["household_timezone"])
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise _invalid("household_timezone", "Choose a time zone such as America/Edmonton.") from exc
    if "trusted_device_days" in data and not 0 <= data["trusted_device_days"] <= MAX_TRUSTED_DEVICE_DAYS:
        raise _invalid("trusted_device_days", f"Use 0 to {MAX_TRUSTED_DEVICE_DAYS} days.")
    if data.get("sms_provider", "none") not in SMS_PROVIDERS:
        raise _invalid("sms_provider", "Use none, twilio or android_gateway.")
    if data.get("sms_provider") in ("twilio", "android_gateway") and not _sms_configured(data["sms_provider"]):
        raise _invalid("sms_provider", "That provider's credentials are not in the server's .env file.")


@transaction.atomic
def update(actor: User, data: dict[str, Any], request: HttpRequest) -> dict[str, Any]:
    _validate(data)
    changed = {k: v for k, v in data.items() if k in EDITABLE and get_setting(k) != v}
    for key, value in changed.items():
        set_setting(key, value)
    if changed:
        audit.record("settings.changed", actor_id=actor.pk, target_type="settings", ip=audit.address(request),
                     keys=sorted(changed))  # fmt: skip
    if "household_timezone" in changed:
        regenerate_all()
    return current()
