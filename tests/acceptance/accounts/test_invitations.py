"""Acceptance tests for REQ-002 (SPEC-001): one test per acceptance criterion."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    accept,
    create_account,
    invite,
    latest_email_text,
    latest_sms_text,
    setup_link_token,
    sign_in,
    unique_email,
    unique_phone,
)


def lasts_72_hours(expires_at: str) -> bool:
    remaining = datetime.fromisoformat(expires_at) - datetime.now(UTC)
    return timedelta(hours=71, minutes=55) < remaining <= timedelta(hours=72, minutes=1)


@pytest.mark.req("REQ-002")
@pytest.mark.spec("SPEC-001")
def test_req002_c1_administrator_creates_invitation_email_address(
    base_url: str, client: httpx.Client, admin_account: Account, client_factory: Callable[[], httpx.Client]
) -> None:
    """REQ-002 criterion 1: WHEN an administrator creates an invitation with an email address THE SYSTEM SHALL send an email containing a single-use link that expires after 72 hours."""
    assert sign_in(client, admin_account).status_code == 200
    email, token, invitation = invite(client, "guardian", "grandma")
    assert invitation["channel"] == "email" and invitation["status"] == "pending"
    assert lasts_72_hours(invitation["expires_at"])
    invitee = client_factory()
    preview = invitee.get(f"/v1/invitation-tokens/{token}")
    assert preview.status_code == 200 and lasts_72_hours(preview.json()["expires_at"])
    accept(base_url, token, email)
    spent = invitee.get(f"/v1/invitation-tokens/{token}")
    assert spent.status_code == 410  # single use


@pytest.mark.req("REQ-002")
@pytest.mark.spec("SPEC-001")
def test_req002_c2_administrator_creates_invitation_mobile_number(client: httpx.Client, admin_account: Account) -> None:
    """REQ-002 criterion 2: WHEN an administrator creates an invitation with a mobile number THE SYSTEM SHALL send an SMS containing a single-use link that expires after 72 hours."""
    assert sign_in(client, admin_account).status_code == 200
    phone = unique_phone()
    response = client.post(
        "/v1/invitations", json={"channel": "sms", "destination": phone, "role": "member", "display_name": "Maya"}
    )
    assert response.status_code == 201, response.text
    assert response.json()["channel"] == "sms" and lasts_72_hours(response.json()["expires_at"])
    text = latest_sms_text(phone)
    assert "72 hours" in text
    token = setup_link_token(text)
    preview = client.get(f"/v1/invitation-tokens/{token}")
    assert preview.status_code == 200 and preview.json()["role"] == "member"


@pytest.mark.req("REQ-002")
@pytest.mark.spec("SPEC-001")
def test_req002_c3_administrator_revokes_re_sends_invitation(client: httpx.Client, admin_account: Account) -> None:
    """REQ-002 criterion 3: WHEN an administrator revokes or re-sends an invitation THE SYSTEM SHALL invalidate the previous link."""
    assert sign_in(client, admin_account).status_code == 200
    email, first, invitation = invite(client, "member", "resend")
    resent = client.post(f"/v1/invitations/{invitation['id']}/resends")
    assert resent.status_code == 202
    second = setup_link_token(latest_email_text(email, after=1))
    assert second != first
    assert client.get(f"/v1/invitation-tokens/{first}").status_code in (404, 410)
    assert client.get(f"/v1/invitation-tokens/{second}").status_code == 200
    assert client.delete(f"/v1/invitations/{invitation['id']}").status_code == 204
    revoked = client.get(f"/v1/invitation-tokens/{second}")
    assert revoked.status_code == 410
    assert revoked.headers["content-type"].startswith("application/problem+json")


@pytest.mark.req("REQ-002")
@pytest.mark.spec("SPEC-001")
def test_req002_c4_non_administrator_creates_invitation(
    base_url: str, client: httpx.Client, admin_account: Account
) -> None:
    """REQ-002 criterion 4: WHEN a non-administrator creates an invitation THE SYSTEM SHALL respond 403."""
    guardian = create_account(base_url, admin_account, "guardian", "dad")
    assert sign_in(client, guardian).status_code == 200
    response = client.post(
        "/v1/invitations", json={"channel": "email", "destination": unique_email("nope"), "role": "member"}
    )
    assert response.status_code == 403
    assert response.headers["content-type"].startswith("application/problem+json")
