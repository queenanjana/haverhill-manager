"""Unit tests for invitations, accepting them and role checks (REQ-002, REQ-003, REQ-007)."""

import re
from collections.abc import Callable

import pytest
from django.core import mail
from django.test import Client

from accounts.models import Invitation, User
from tests.unit.conftest import last_code, sign_in

JSON = "application/json"
NEW_PASSWORD = "maple syrup on pancakes"  # noqa: S105  # test value


def invite(client: Client, destination: str = "grandma@example.com", **extra: object) -> dict[str, object]:
    body = {"channel": "email", "destination": destination, "role": "guardian", "display_name": "Grandma"}
    response = client.post("/v1/invitations", body | extra, content_type=JSON)
    assert response.status_code == 201, response.content
    result: dict[str, object] = response.json()
    return result


def link_token() -> str:
    match = re.search(r"/invite/([A-Za-z0-9_-]+)", str(mail.outbox[-1].body))
    assert match is not None
    return match.group(1)


@pytest.fixture
def admin_client(client: Client, make_user: Callable[..., User]) -> Client:
    make_user()
    sign_in(client)
    return client


@pytest.mark.req("REQ-002")
def test_invitation_by_email_sends_single_use_link(admin_client: Client) -> None:
    body = invite(admin_client)
    assert body["status"] == "pending" and body["destination_hint"] == "gr•••@example.com"
    assert set(body) >= {"id", "channel", "role", "member_id", "invited_by", "expires_at", "created_at"}
    assert "72 hours" in str(mail.outbox[-1].body)
    assert admin_client.get(f"/v1/invitation-tokens/{link_token()}").status_code == 200
    listed = admin_client.get("/v1/invitations").json()
    assert [row["id"] for row in listed["data"]] == [body["id"]] and listed["has_more"] is False


@pytest.mark.req("REQ-002")
def test_sms_invitation_needs_sms_set_up(admin_client: Client) -> None:
    response = admin_client.post(
        "/v1/invitations", {"channel": "sms", "destination": "4035550142", "role": "member"}, content_type=JSON
    )
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "channel"


@pytest.mark.req("REQ-002")
def test_resend_and_revoke_invalidate_previous_link(admin_client: Client) -> None:
    body = invite(admin_client)
    first = link_token()
    assert admin_client.post(f"/v1/invitations/{body['id']}/resends").status_code == 202
    second = link_token()
    assert admin_client.get(f"/v1/invitation-tokens/{first}").status_code == 404
    assert admin_client.get(f"/v1/invitation-tokens/{second}").status_code == 200
    assert admin_client.delete(f"/v1/invitations/{body['id']}").status_code == 204
    assert admin_client.get(f"/v1/invitation-tokens/{second}").status_code == 410


@pytest.mark.req("REQ-002")
def test_idempotency_key_returns_first_response(admin_client: Client) -> None:
    body = {"channel": "email", "destination": "aunt@example.com", "role": "guardian"}
    first = admin_client.post("/v1/invitations", body, content_type=JSON, headers={"Idempotency-Key": "k1"})
    again = admin_client.post("/v1/invitations", body, content_type=JSON, headers={"Idempotency-Key": "k1"})
    assert first.status_code == again.status_code == 201
    assert first.json()["id"] == again.json()["id"] and len(mail.outbox) == 2  # sign-in code + one invitation


@pytest.mark.req("REQ-002")
@pytest.mark.req("REQ-007")
def test_non_admin_cannot_invite(client: Client, make_user: Callable[..., User]) -> None:
    make_user(email="dad@example.com", role="guardian")
    sign_in(client, "dad@example.com")
    response = client.post(
        "/v1/invitations", {"channel": "email", "destination": "x@example.com", "role": "member"}, content_type=JSON
    )
    assert response.status_code == 403
    assert client.get("/v1/admin/users").status_code == 403
    assert Client().get("/v1/admin/users").status_code == 401


@pytest.mark.req("REQ-003")
def test_accepting_invitation_creates_and_signs_in_user(admin_client: Client) -> None:
    invite(admin_client)
    token = link_token()
    invitee = Client()
    preview = invitee.get(f"/v1/invitation-tokens/{token}").json()
    assert preview["household_name"] == "Haverhill" and preview["role"] == "guardian"
    weak = invitee.post(f"/v1/invitation-tokens/{token}/acceptances", {"password": "short"}, content_type=JSON)
    assert weak.status_code == 422
    started = invitee.post(f"/v1/invitation-tokens/{token}/acceptances", {"password": NEW_PASSWORD}, content_type=JSON)
    assert started.status_code == 202
    assert not User.objects.filter(email="grandma@example.com").exists()
    done = invitee.post(
        "/v1/auth/mfa-verifications",
        {"challenge_id": started.json()["challenge_id"], "code": last_code()},
        content_type=JSON,
    )
    assert done.status_code == 200
    assert done.json()["user"]["role"] == "guardian" and done.json()["user"]["display_name"] == "Grandma"
    assert Invitation.objects.get(kind="invitation").accepted_at is not None
    assert invitee.get(f"/v1/invitation-tokens/{token}").status_code == 410
    assert User.objects.get(email="grandma@example.com").check_password(NEW_PASSWORD)


@pytest.mark.req("REQ-002")
def test_cannot_invite_existing_user(admin_client: Client) -> None:
    response = admin_client.post(
        "/v1/invitations", {"channel": "email", "destination": "Admin@Example.com", "role": "member"}, content_type=JSON
    )
    assert response.status_code == 409
