"""Acceptance tests for REQ-004 (SPEC-001): one test per acceptance criterion."""

import re
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    emails_to,
    latest_code,
    latest_email_text,
    set_clock,
    sign_in,
    start_sign_in,
)

DAY = 86400


def comparable(problem: dict[str, object]) -> dict[str, object]:
    return {k: v for k, v in problem.items() if k not in ("instance", "request_id")}


@pytest.mark.req("REQ-004")
@pytest.mark.spec("SPEC-001")
def test_req004_c1_submits_correct_identifier_password(client: httpx.Client, admin_account: Account) -> None:
    """REQ-004 criterion 1: WHEN a user submits a correct identifier and password THE SYSTEM SHALL send a 6-digit code valid for 10 minutes to the user's second-factor channel and respond 202 without starting a session."""
    before = len(emails_to(admin_account.email))
    response = start_sign_in(client, admin_account)
    assert response.status_code == 202
    body = response.json()
    assert body["channel"] == "email" and body["challenge_id"]
    lifetime = datetime.fromisoformat(body["expires_at"]) - datetime.now(UTC)
    assert timedelta(minutes=9) < lifetime <= timedelta(minutes=10, seconds=5)
    assert re.search(r"\b\d{6}\b", latest_email_text(admin_account.email, before))
    assert client.get("/v1/me").status_code == 401  # no session yet


@pytest.mark.req("REQ-004")
@pytest.mark.spec("SPEC-001")
def test_req004_c2_submits_correct_code_before_expires(client: httpx.Client, admin_account: Account) -> None:
    """REQ-004 criterion 2: WHEN the user submits the correct code before it expires THE SYSTEM SHALL start a session and respond 200 with the user's profile."""
    response = sign_in(client, admin_account)
    assert response.status_code == 200
    profile = response.json()["user"]
    assert profile["email"] == admin_account.email and profile["role"] == "admin"
    assert response.json()["session_expires_at"]
    assert client.get("/v1/me").json()["id"] == admin_account.user_id


@pytest.mark.req("REQ-004")
@pytest.mark.spec("SPEC-001")
def test_req004_c3_wrong_identifier_password_submitted(client: httpx.Client, admin_account: Account) -> None:
    """REQ-004 criterion 3: WHEN a wrong identifier or password is submitted THE SYSTEM SHALL respond 401 with the same problem detail whether or not the account exists."""
    wrong_password = client.post(
        "/v1/auth/sessions", json={"identifier": admin_account.email, "password": "definitely not it"}
    )
    no_account = client.post(
        "/v1/auth/sessions", json={"identifier": "nobody-here@acceptance.test", "password": "definitely not it"}
    )
    assert wrong_password.status_code == no_account.status_code == 401
    assert wrong_password.headers["content-type"].startswith("application/problem+json")
    assert comparable(wrong_password.json()) == comparable(no_account.json())


@pytest.mark.req("REQ-004")
@pytest.mark.spec("SPEC-001")
def test_req004_c4_code_wrong_5_times(client: httpx.Client, admin_account: Account) -> None:
    """REQ-004 criterion 4: WHEN a code is wrong 5 times THE SYSTEM SHALL invalidate that challenge."""
    before = len(emails_to(admin_account.email))
    challenge = start_sign_in(client, admin_account).json()["challenge_id"]
    code = latest_code(admin_account.email, before)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        attempt = client.post("/v1/auth/mfa-verifications", json={"challenge_id": challenge, "code": wrong})
        assert attempt.status_code == 401
    final = client.post("/v1/auth/mfa-verifications", json={"challenge_id": challenge, "code": code})
    assert final.status_code == 410
    assert client.get("/v1/me").status_code == 401


@pytest.mark.req("REQ-004")
@pytest.mark.spec("SPEC-001")
def test_req004_c5_turns_trust_device_sign(
    base_url: str, client_factory: Callable[[], httpx.Client], admin_account: Account
) -> None:
    """REQ-004 criterion 5: WHEN the user turns on "trust this device" at sign-in THE SYSTEM SHALL skip the code on that device for up to 30 days (admin-configurable, never more than 30)."""
    device, other_device = client_factory(), client_factory()
    assert sign_in(device, admin_account, trust_device=True).status_code == 200
    assert device.delete("/v1/auth/sessions/current").status_code == 204
    set_clock(base_url, 29 * DAY)
    before = len(emails_to(admin_account.email))
    again = start_sign_in(device, admin_account)
    assert again.status_code == 200 and again.json()["user"]["id"] == admin_account.user_id
    assert len(emails_to(admin_account.email)) == before  # no code sent
    assert start_sign_in(other_device, admin_account).status_code == 202  # only the trusted device skips it


@pytest.mark.req("REQ-004")
@pytest.mark.spec("SPEC-001")
def test_req004_c6_30_days_passed_since_last_entered(
    base_url: str, client: httpx.Client, admin_account: Account
) -> None:
    """REQ-004 criterion 6: WHEN 30 days have passed since a user last entered a password and code on a device THE SYSTEM SHALL require a full sign-in there, trusted or not."""
    assert sign_in(client, admin_account, trust_device=True).status_code == 200
    set_clock(base_url, 30 * DAY + 60)
    assert client.get("/v1/me").status_code == 401  # the session ended too
    assert start_sign_in(client, admin_account).status_code == 202
