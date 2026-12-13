"""Acceptance tests for REQ-035 (SPEC-001): one test per acceptance criterion. Staging starts with the Android
gateway double as its SMS provider; each test puts the provider back."""

import httpx
import pytest

from tests.acceptance.conftest import Account, new_client, sign_in, sms_to, unique_phone, wait_for

pytestmark = pytest.mark.usefixtures("restore_settings")


def sms_invitation(c: httpx.Client, phone: str) -> httpx.Response:
    return c.post(
        "/v1/invitations", json={"channel": "sms", "destination": phone, "role": "member", "display_name": "Maya"}
    )


@pytest.mark.req("REQ-035")
@pytest.mark.spec("SPEC-001")
def test_req035_c1_sms_provider_none(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-035 criterion 1: WHEN the SMS provider is `none` THE SYSTEM SHALL hide SMS everywhere and refuse SMS invitations with 422."""
    assert admin_client.patch("/v1/admin/settings", json={"sms_provider": "none"}).status_code == 200
    refused = sms_invitation(admin_client, unique_phone())
    assert refused.status_code == 422, refused.text
    assert refused.headers["Content-Type"].startswith("application/problem+json")
    with new_client(base_url) as c:
        assert sign_in(c, admin_account).status_code == 200
        assert c.get("/v1/me").json()["sms_enabled"] is False
        mfa = c.patch("/v1/me", json={"mfa_channel": "sms"})
        assert mfa.status_code == 422
    assert admin_client.get("/v1/admin/settings").json()["sms"]["configured"] is False


@pytest.mark.req("REQ-035")
@pytest.mark.spec("SPEC-001")
def test_req035_c2_provider_changed(admin_client: httpx.Client) -> None:
    """REQ-035 criterion 2: WHEN the provider is changed THE SYSTEM SHALL use the new provider for the next message without a restart."""
    assert admin_client.patch("/v1/admin/settings", json={"sms_provider": "none"}).status_code == 200
    phone = unique_phone()
    assert sms_invitation(admin_client, phone).status_code == 422
    assert admin_client.patch("/v1/admin/settings", json={"sms_provider": "android_gateway"}).status_code == 200
    assert admin_client.get("/v1/me").json()["sms_enabled"] is True
    sent = sms_invitation(admin_client, phone)
    assert sent.status_code == 201, sent.text
    assert wait_for(lambda: sms_to(phone), timeout=30)
    unconfigured = admin_client.patch("/v1/admin/settings", json={"sms_provider": "twilio"})
    assert unconfigured.status_code == 422  # staging has no Twilio credentials
