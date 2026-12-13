"""Acceptance tests for REQ-006 (SPEC-001): one test per acceptance criterion."""

from collections.abc import Callable
from dataclasses import replace

import httpx
import pytest

from tests.acceptance.conftest import Account, emails_to, latest_code, sign_in, start_sign_in, unique_email

NEW_PASSWORD = "a different long passphrase for reset"  # noqa: S105  # test value, never a real secret


@pytest.mark.req("REQ-006")
@pytest.mark.spec("SPEC-001")
def test_req006_c1_reset_requested_identifier(client: httpx.Client, admin_account: Account) -> None:
    """REQ-006 criterion 1: WHEN a reset is requested for any identifier THE SYSTEM SHALL respond 202 and, only if the account exists and is active, send a code."""
    nobody = unique_email("nobody")
    before = len(emails_to(admin_account.email))
    known = client.post("/v1/auth/password-resets", json={"identifier": admin_account.email})
    unknown = client.post("/v1/auth/password-resets", json={"identifier": nobody})
    assert known.status_code == unknown.status_code == 202
    assert set(known.json()) == set(unknown.json())
    assert len(latest_code(admin_account.email, before)) == 6
    assert emails_to(nobody) == []


@pytest.mark.req("REQ-006")
@pytest.mark.spec("SPEC-001")
def test_req006_c2_correct_code_valid_new_password_submitted(
    client: httpx.Client, admin_account: Account, client_factory: Callable[[], httpx.Client]
) -> None:
    """REQ-006 criterion 2: WHEN the correct code and a valid new password are submitted THE SYSTEM SHALL change the password and end all of the user's sessions and trusted devices."""
    assert sign_in(client, admin_account, trust_device=True).status_code == 200
    assert client.get("/v1/me").status_code == 200
    resetter = client_factory()
    before = len(emails_to(admin_account.email))
    reset_id = resetter.post("/v1/auth/password-resets", json={"identifier": admin_account.email}).json()["reset_id"]
    confirmed = resetter.post(
        f"/v1/auth/password-resets/{reset_id}/confirmations",
        json={"code": latest_code(admin_account.email, before), "password": NEW_PASSWORD},
    )
    assert confirmed.status_code == 204
    assert client.get("/v1/me").status_code == 401  # session ended
    assert start_sign_in(client, admin_account).status_code == 401  # old password no longer works
    updated = replace(admin_account, password=NEW_PASSWORD)
    assert start_sign_in(client, updated).status_code == 202  # trusted device forgotten: a code is required again
