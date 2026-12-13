"""Unit tests for the Telegram client's error reasons (REQ-018 failed deliveries, REQ-029 delivery log)."""

import httpx
import pytest
import respx
from django.test import override_settings

from notifications.clients import telegram
from notifications.clients.errors import DeliveryError


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("notifications.clients.http.time.sleep", lambda seconds: None)


@pytest.mark.req("REQ-018", "REQ-029")
@respx.mock
def test_a_gateway_error_keeps_telegrams_reason() -> None:
    with override_settings(TELEGRAM_API_BASE="https://tg.test", TELEGRAM_BOT_TOKEN="t"):
        route = respx.post("https://tg.test/bott/sendMessage").mock(
            return_value=httpx.Response(502, json={"ok": False, "description": "Bad Gateway"})
        )
        with pytest.raises(DeliveryError) as raised:
            telegram.send_message(-5, "hi")
    assert route.call_count == 1  # deliveries retry later themselves (REQ-018)
    assert str(raised.value) == "Telegram refused sendMessage: Bad Gateway"
    assert raised.value.retryable
