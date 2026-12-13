"""Unit tests for password reset and managing my account (REQ-006, REQ-010)."""

from collections.abc import Callable

import pytest
from django.core import mail
from django.test import Client

from accounts.models import TrustedDevice, User
from tests.unit.conftest import PASSWORD, last_code, sign_in

JSON = "application/json"
NEW_PASSWORD = "a brand new long passphrase"  # noqa: S105  # test value


@pytest.mark.req("REQ-006")
def test_reset_answers_the_same_for_unknown_identifier(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    known = client.post("/v1/auth/password-resets", {"identifier": "admin@example.com"}, content_type=JSON)
    unknown = client.post("/v1/auth/password-resets", {"identifier": "nobody@example.com"}, content_type=JSON)
    assert known.status_code == unknown.status_code == 202
    assert set(known.json()) == set(unknown.json()) == {"reset_id", "expires_at"}
    assert len(mail.outbox) == 1
    gone = client.post(
        f"/v1/auth/password-resets/{unknown.json()['reset_id']}/confirmations",
        {"code": "123456", "password": NEW_PASSWORD},
        content_type=JSON,
    )
    assert gone.status_code == 410


@pytest.mark.req("REQ-006")
def test_reset_changes_password_and_ends_sessions_and_trust(client: Client, make_user: Callable[..., User]) -> None:
    user = make_user()
    sign_in(client, trust=True)
    assert TrustedDevice.objects.filter(user=user).count() == 1
    other = Client()
    reset = other.post("/v1/auth/password-resets", {"identifier": "admin@example.com"}, content_type=JSON).json()
    url = f"/v1/auth/password-resets/{reset['reset_id']}/confirmations"
    assert other.post(url, {"code": last_code(), "password": "short"}, content_type=JSON).status_code == 422
    assert other.post(url, {"code": last_code(), "password": NEW_PASSWORD}, content_type=JSON).status_code == 204
    assert client.get("/v1/me").status_code == 401
    assert TrustedDevice.objects.filter(user=user).count() == 0
    user.refresh_from_db()
    assert user.check_password(NEW_PASSWORD) and not user.check_password(PASSWORD)


@pytest.mark.req("REQ-010")
def test_email_change_waits_for_code(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    sign_in(client)
    started = client.patch("/v1/me", {"email": "new@example.com"}, content_type=JSON)
    assert started.status_code == 202
    assert mail.outbox[-1].to == ["new@example.com"]
    assert client.get("/v1/me").json()["email"] == "admin@example.com"
    done = client.post(
        "/v1/auth/mfa-verifications",
        {"challenge_id": started.json()["challenge_id"], "code": last_code()},
        content_type=JSON,
    )
    assert done.status_code == 204
    assert client.get("/v1/me").json()["email"] == "new@example.com"


@pytest.mark.req("REQ-010")
def test_password_change_needs_current_and_ends_other_sessions(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    sign_in(client)
    other = Client()
    sign_in(other)
    wrong = client.put("/v1/me/password", {"current_password": "nope", "new_password": NEW_PASSWORD}, content_type=JSON)
    assert wrong.status_code == 422 and wrong.json()["errors"][0]["field"] == "current_password"
    ok = client.put("/v1/me/password", {"current_password": PASSWORD, "new_password": NEW_PASSWORD}, content_type=JSON)
    assert ok.status_code == 204
    assert client.get("/v1/me").status_code == 200
    assert other.get("/v1/me").status_code == 401


@pytest.mark.req("REQ-010")
def test_time_zone_defaults_to_household_and_validates(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    sign_in(client)
    me = client.get("/v1/me").json()
    assert me["timezone"] is None and me["household_timezone"] == "America/Edmonton"
    bad = client.patch("/v1/me", {"timezone": "Mars/Olympus"}, content_type=JSON)
    assert bad.status_code == 422
    good = client.patch("/v1/me", {"timezone": "America/Toronto", "display_name": "Anjana"}, content_type=JSON)
    assert good.status_code == 200 and good.json()["timezone"] == "America/Toronto"
    assert client.patch("/v1/me", {"timezone": None}, content_type=JSON).json()["timezone"] is None


@pytest.mark.req("REQ-010")
@pytest.mark.req("REQ-007")
def test_trusted_devices_list_and_remove_only_own(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    sign_in(client, trust=True)
    devices = client.get("/v1/me/trusted-devices").json()["data"]
    assert len(devices) == 1 and devices[0]["current"] is True
    make_user(email="mom@example.com", role="guardian")
    other = Client()
    sign_in(other, "mom@example.com")
    assert other.delete(f"/v1/me/trusted-devices/{devices[0]['id']}").status_code == 404
    assert client.delete(f"/v1/me/trusted-devices/{devices[0]['id']}").status_code == 204
