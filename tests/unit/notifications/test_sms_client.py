"""Unit tests for the SMS client's providers, timeouts and retries (REQ-004 codes; REQ-035 groundwork)."""

import httpx
import pytest
import respx
from django.test import override_settings

from notifications.clients import sms
from notifications.clients.errors import DeliveryError

pytestmark = pytest.mark.django_db  # the provider setting lives in the settings table (REQ-035)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("notifications.clients.http.time.sleep", lambda seconds: None)


@pytest.mark.req("REQ-004")
def test_none_provider_refuses() -> None:
    with override_settings(SMS_PROVIDER="none"), pytest.raises(DeliveryError):
        sms.send_sms("+14035550142", "hi")


@pytest.mark.req("REQ-004")
@respx.mock
def test_twilio_retries_503_then_succeeds() -> None:
    route = respx.post("https://api.twilio.test/2010-04-01/Accounts/AC1/Messages.json").mock(
        side_effect=[httpx.Response(503), httpx.Response(201, json={"sid": "SM1"})]
    )
    with override_settings(
        SMS_PROVIDER="twilio",
        TWILIO_BASE_URL="https://api.twilio.test",
        TWILIO_ACCOUNT_SID="AC1",
        TWILIO_AUTH_TOKEN="t",
        TWILIO_FROM_NUMBER="+1",
    ):
        assert sms.send_sms("+14035550142", "hi") == "SM1"
    assert route.call_count == 2


@pytest.mark.req("REQ-004")
@respx.mock
def test_gateway_4xx_not_retried() -> None:
    route = respx.post("http://gw.test/messages").mock(return_value=httpx.Response(400))
    with (
        override_settings(SMS_PROVIDER="android_gateway", SMS_GATEWAY_URL="http://gw.test"),
        pytest.raises(DeliveryError),
    ):
        sms.send_sms("+14035550142", "hi")
    assert route.call_count == 1


@pytest.mark.req("REQ-004")
@respx.mock
def test_network_errors_give_up_after_three() -> None:
    route = respx.post("http://gw.test/messages").mock(side_effect=httpx.ConnectError("down"))
    with (
        override_settings(SMS_PROVIDER="android_gateway", SMS_GATEWAY_URL="http://gw.test"),
        pytest.raises(DeliveryError) as raised,
    ):
        sms.send_sms("+14035550142", "hi")
    assert route.call_count == 3 and raised.value.retryable
