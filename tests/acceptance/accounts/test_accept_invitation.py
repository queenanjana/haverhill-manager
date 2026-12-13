"""Acceptance tests for REQ-003 (SPEC-001): one test per acceptance criterion."""

import httpx
import pytest

from tests.acceptance.conftest import (
    PASSWORD,
    Account,
    accept,
    emails_to,
    invite,
    latest_code,
    new_client,
    set_clock,
    sign_in,
)

HOURS = 3600


@pytest.mark.req("REQ-003")
@pytest.mark.spec("SPEC-001")
def test_req003_c1_invitee_opens_valid_invitation_link(client: httpx.Client, admin_account: Account) -> None:
    """REQ-003 criterion 1: WHEN an invitee opens a valid invitation link THE SYSTEM SHALL show the household name, role and masked destination."""
    assert sign_in(client, admin_account).status_code == 200
    email, token, _ = invite(client, "guardian", "aunt")
    preview = client.get(f"/v1/invitation-tokens/{token}")
    assert preview.status_code == 200
    body = preview.json()
    assert body["household_name"] and body["role"] == "guardian"
    assert "•" in body["destination_hint"] and email not in body["destination_hint"]
    assert body["destination_hint"].endswith("@" + email.split("@")[1])


@pytest.mark.req("REQ-003")
@pytest.mark.spec("SPEC-001")
def test_req003_c2_invitee_submits_password_least_12_characters(client: httpx.Client, admin_account: Account) -> None:
    """REQ-003 criterion 2: WHEN an invitee submits a password of at least 12 characters that is not on the breached-password list THE SYSTEM SHALL send a verification code to the invited destination."""
    assert sign_in(client, admin_account).status_code == 200
    email, token, _ = invite(client, "member", "cousin")
    short = client.post(f"/v1/invitation-tokens/{token}/acceptances", json={"password": "too short"})
    assert short.status_code == 422
    breached = client.post(f"/v1/invitation-tokens/{token}/acceptances", json={"password": "password1234"})
    assert breached.status_code == 422
    before = len(emails_to(email))
    started = client.post(f"/v1/invitation-tokens/{token}/acceptances", json={"password": PASSWORD})
    assert started.status_code == 202
    assert started.json()["challenge_id"] and started.json()["channel"] == "email"
    assert len(latest_code(email, before)) == 6


@pytest.mark.req("REQ-003")
@pytest.mark.spec("SPEC-001")
def test_req003_c3_invitee_enters_correct_code(base_url: str, client: httpx.Client, admin_account: Account) -> None:
    """REQ-003 criterion 3: WHEN the invitee enters the correct code THE SYSTEM SHALL activate the account, mark the invitation accepted and sign the invitee in."""
    assert sign_in(client, admin_account).status_code == 200
    email, token, invitation = invite(client, "guardian", "uncle", "Uncle Raj")
    invitee = accept(base_url, token, email)
    assert invitee.user_id
    statuses = {row["id"]: row["status"] for row in client.get("/v1/invitations").json()["data"]}
    assert statuses[invitation["id"]] == "accepted"
    with new_client(base_url) as fresh:
        signed_in = sign_in(fresh, invitee)
        assert signed_in.status_code == 200
        assert signed_in.json()["user"]["role"] == "guardian"
        assert signed_in.json()["user"]["display_name"] == "Uncle Raj"


@pytest.mark.req("REQ-003")
@pytest.mark.spec("SPEC-001")
def test_req003_c4_expired_revoked_used_invitation_link_opened(
    base_url: str, client: httpx.Client, admin_account: Account
) -> None:
    """REQ-003 criterion 4: WHEN an expired, revoked or used invitation link is opened THE SYSTEM SHALL respond 410 with a problem detail."""
    assert sign_in(client, admin_account).status_code == 200
    used_email, used, _ = invite(client, "member", "used")
    accept(base_url, used, used_email)
    _, revoked, revoked_invitation = invite(client, "member", "revoked")
    assert client.delete(f"/v1/invitations/{revoked_invitation['id']}").status_code == 204
    _, expired, _ = invite(client, "member", "expired")
    for token in (used, revoked):
        response = client.get(f"/v1/invitation-tokens/{token}")
        assert response.status_code == 410
        assert response.headers["content-type"].startswith("application/problem+json")
        assert response.json()["status"] == 410
    set_clock(base_url, 73 * HOURS)
    response = client.get(f"/v1/invitation-tokens/{expired}")
    assert response.status_code == 410
    assert response.headers["content-type"].startswith("application/problem+json")
