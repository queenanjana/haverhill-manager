"""Unit tests for create-admin and the password-setup link (REQ-001)."""

import re
from io import StringIO

import pytest
from django.core import mail
from django.core.management import CommandError, call_command
from django.test import Client

from accounts.models import User
from tests.unit.conftest import last_code

JSON = "application/json"


def create_admin(*args: str) -> str:
    out = StringIO()
    call_command("create_admin", *args, stdout=out)
    return out.getvalue()


def token_from(output: str) -> str:
    match = re.search(r"/invite/([A-Za-z0-9_-]+)", output)
    assert match is not None
    return match.group(1)


@pytest.mark.req("REQ-001")
def test_create_admin_prints_setup_link(db: None) -> None:
    output = create_admin("--email", "Boss@Example.com")
    user = User.objects.get()
    assert user.role == "admin" and user.is_active and user.email == "boss@example.com"
    assert not user.has_usable_password()
    assert "https://testserver/invite/" in output


@pytest.mark.req("REQ-001")
def test_create_admin_refuses_second_admin_without_force(db: None) -> None:
    create_admin("--email", "one@example.com")
    with pytest.raises(CommandError):
        create_admin("--email", "two@example.com")
    create_admin("--email", "two@example.com", "--force")
    assert User.objects.filter(role="admin").count() == 2


@pytest.mark.req("REQ-001")
def test_create_admin_with_phone(db: None) -> None:
    create_admin("--phone", "(403) 555-0142")
    assert User.objects.get().phone_e164 == "+14035550142"


@pytest.mark.req("REQ-001")
def test_setup_link_sets_password_after_code(client: Client, db: None) -> None:
    token = token_from(create_admin("--email", "boss@example.com"))
    preview = client.get(f"/v1/invitation-tokens/{token}")
    assert preview.status_code == 200 and preview.json()["role"] == "admin"
    weak = client.post(f"/v1/invitation-tokens/{token}/acceptances", {"password": "short"}, content_type=JSON)
    assert weak.status_code == 422
    started = client.post(
        f"/v1/invitation-tokens/{token}/acceptances",
        {"password": "a strong new passphrase", "display_name": "Boss"},
        content_type=JSON,
    )
    assert started.status_code == 202
    done = client.post(
        "/v1/auth/mfa-verifications",
        {"challenge_id": started.json()["challenge_id"], "code": last_code()},
        content_type=JSON,
    )
    assert done.status_code == 200 and done.json()["user"]["display_name"] == "Boss"
    assert User.objects.get().check_password("a strong new passphrase")
    assert client.get(f"/v1/invitation-tokens/{token}").status_code == 410
    assert len(mail.outbox) == 1


@pytest.mark.req("REQ-001")
def test_account_creation_without_invitation_is_404(client: Client, db: None) -> None:
    assert client.get("/v1/invitation-tokens/not-a-token").status_code == 404
    assert (
        client.post(
            "/v1/invitation-tokens/not-a-token/acceptances", {"password": "a strong new passphrase"}, content_type=JSON
        ).status_code
        == 404
    )
    assert client.post("/v1/users", {}, content_type=JSON).status_code == 404
