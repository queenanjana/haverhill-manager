"""Outbound HTTP for provider clients: connect and read timeouts, and retries on network errors, 429 and 502-504
with backoff (honouring Retry-After). TLS verification is never turned off."""

import logging
import random
import time

import httpx

from notifications.clients.errors import DeliveryError

logger = logging.getLogger(__name__)
TIMEOUT = httpx.Timeout(10.0, connect=5.0)
RETRY_STATUSES = {429, 502, 503, 504}
MAX_ATTEMPTS = 3


def post(
    url: str, label: str, attempts: int = MAX_ATTEMPTS, answer_last: bool = False, **kwargs: object
) -> httpx.Response:
    """With `answer_last`, a provider that still answers 429 or 502-504 after the last attempt has its response
    returned, so the client can report the provider's own reason instead of only the status code."""
    last_error = "no attempt"
    for attempt in range(1, attempts + 1):
        started = time.monotonic()
        try:
            response = httpx.post(url, **({"timeout": TIMEOUT} | kwargs))  # type: ignore[arg-type]  # kwargs forwarded
        except httpx.TransportError as exc:
            last_error = type(exc).__name__
            logger.warning("%s POST %s attempt %d failed: %s", label, httpx.URL(url).host, attempt, last_error)
        else:
            logger.info(
                "%s POST %s%s -> %d in %.0f ms (attempt %d)",
                label,
                httpx.URL(url).host,
                httpx.URL(url).path,
                response.status_code,
                (time.monotonic() - started) * 1000,
                attempt,
            )
            if response.status_code not in RETRY_STATUSES or (answer_last and attempt == attempts):
                return response
            last_error = f"HTTP {response.status_code}"
            retry_after = response.headers.get("Retry-After", "")
            if retry_after.isdigit() and attempt < attempts:
                time.sleep(min(int(retry_after), 10))
                continue
        if attempt < attempts:
            time.sleep(min(2 ** (attempt - 1) + random.random(), 10))  # noqa: S311  # jitter, not crypto
    raise DeliveryError(f"{label} unreachable: {last_error}", retryable=True)
