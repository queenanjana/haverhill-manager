"""SMS providers (REQ-035): `none`, `twilio` (REST API) or `android_gateway` (a phone on the LAN).

Every call has connect and read timeouts and retries network errors, 429 and 502-504 with backoff.
"""

import logging
import random
import time
from typing import Protocol

import httpx
from django.conf import settings

from notifications.clients.errors import DeliveryError

logger = logging.getLogger(__name__)
TIMEOUT = httpx.Timeout(10.0, connect=5.0)
RETRY_STATUSES = {429, 502, 503, 504}
MAX_ATTEMPTS = 3


class SmsProvider(Protocol):
    name: str

    def send(self, to: str, body: str) -> str: ...


def _post(url: str, attempts: int = MAX_ATTEMPTS, **kwargs: object) -> httpx.Response:
    last_error = "no attempt"
    for attempt in range(1, attempts + 1):
        started = time.monotonic()
        try:
            response = httpx.post(url, timeout=TIMEOUT, **kwargs)  # type: ignore[arg-type]  # kwargs forwarded
        except httpx.TransportError as exc:
            last_error = type(exc).__name__
            logger.warning("SMS POST %s attempt %d failed: %s", httpx.URL(url).host, attempt, last_error)
        else:
            logger.info(
                "SMS POST %s%s -> %d in %.0f ms (attempt %d)",
                httpx.URL(url).host,
                httpx.URL(url).path,
                response.status_code,
                (time.monotonic() - started) * 1000,
                attempt,
            )
            if response.status_code not in RETRY_STATUSES:
                return response
            last_error = f"HTTP {response.status_code}"
            retry_after = response.headers.get("Retry-After", "")
            if retry_after.isdigit() and attempt < attempts:
                time.sleep(min(int(retry_after), 10))
                continue
        if attempt < attempts:
            time.sleep(min(2 ** (attempt - 1) + random.random(), 10))  # noqa: S311  # jitter, not crypto
    raise DeliveryError(f"SMS provider unreachable: {last_error}", retryable=True)


class NoSms:
    name = "none"

    def send(self, to: str, body: str) -> str:
        raise DeliveryError("SMS is turned off (SMS_PROVIDER=none)")


class Twilio:
    name = "twilio"

    def send(self, to: str, body: str) -> str:
        sid = settings.TWILIO_ACCOUNT_SID
        url = f"{settings.TWILIO_BASE_URL}/2010-04-01/Accounts/{sid}/Messages.json"
        response = _post(
            url,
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
        response = _post(
            f"{settings.SMS_GATEWAY_URL.rstrip('/')}/messages",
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
    chosen = name or settings.SMS_PROVIDER or "none"
    return PROVIDERS.get(chosen, NoSms)()


def sms_enabled() -> bool:
    return provider().name != "none"


def send_sms(to: str, body: str) -> str:
    return provider().send(to, body)
