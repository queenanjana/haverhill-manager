"""SMS providers (REQ-035): `none`, `twilio` (REST API) or `android_gateway` (a phone on the LAN).

Every call has connect and read timeouts and retries network errors, 429 and 502-504 with backoff.
"""

from typing import Protocol

from django.conf import settings

from core.settings_service import get_setting
from notifications.clients.errors import DeliveryError
from notifications.clients.http import post


class SmsProvider(Protocol):
    name: str

    def send(self, to: str, body: str) -> str: ...


class NoSms:
    name = "none"

    def send(self, to: str, body: str) -> str:
        raise DeliveryError("SMS is turned off (the SMS provider is none)")


class Twilio:
    name = "twilio"

    def send(self, to: str, body: str) -> str:
        sid = settings.TWILIO_ACCOUNT_SID
        url = f"{settings.TWILIO_BASE_URL}/2010-04-01/Accounts/{sid}/Messages.json"
        response = post(
            url,
            "Twilio",
            auth=(sid, settings.TWILIO_AUTH_TOKEN),
            data={"To": to, "From": settings.TWILIO_FROM_NUMBER, "Body": body},
        )
        if response.status_code >= 400:
            raise DeliveryError(f"Twilio refused the message (HTTP {response.status_code})")
        payload = response.json()
        message_sid = payload.get("sid") if isinstance(payload, dict) else None
        if not isinstance(message_sid, str):
            raise DeliveryError("Twilio response had no message sid")
        return message_sid


class AndroidGateway:
    name = "android_gateway"

    def send(self, to: str, body: str) -> str:
        response = post(
            f"{settings.SMS_GATEWAY_URL.rstrip('/')}/messages",
            "SMS gateway",
            headers={"Authorization": f"Bearer {settings.SMS_GATEWAY_TOKEN}"},
            json={"to": to, "message": body},
        )
        if response.status_code >= 400:
            raise DeliveryError(f"SMS gateway refused the message (HTTP {response.status_code})")
        payload = response.json()
        ref = payload.get("id") if isinstance(payload, dict) else None
        return str(ref) if ref is not None else ""


PROVIDERS: dict[str, type[NoSms] | type[Twilio] | type[AndroidGateway]] = {
    "none": NoSms,
    "twilio": Twilio,
    "android_gateway": AndroidGateway,
}


def provider(name: str | None = None) -> SmsProvider:
    """REQ-035: the admin's `sms_provider` setting wins over the environment, read on every message so a change
    applies to the next one without a restart."""
    chosen = name or get_setting("sms_provider") or settings.SMS_PROVIDER or "none"
    return PROVIDERS.get(chosen, NoSms)()


def sms_enabled() -> bool:
    return provider().name != "none"


def send_sms(to: str, body: str) -> str:
    return provider().send(to, body)
