"""Acceptance tests for REQ-010 (SPEC-001): one test per acceptance criterion."""

from collections.abc import Callable
from dataclasses import replace

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    create_account,
    emails_to,
    latest_code,
    sign_in,
    unique_email,
)

NEW_PASSWORD = "my changed long passphrase"  # noqa: S105  # test value, never a real secret


@pytest.mark.req("REQ-010")
@pytest.mark.spec("SPEC-001")
def test_req010_c1_changes_email_mobile_number(client: httpx.Client, admin_account: Account) -> None:
    """REQ-010 criterion 1: WHEN a user changes their email or mobile number THE SYSTEM SHALL keep the old value until the new one is verified with a code."""
    assert sign_in(client, admin_account).status_code == 200
    new_email = unique_email("moved")
    started = client.patch("/v1/me", json={"email": new_email})
    assert started.status_code == 202
    assert client.get("/v1/me").json()["email"] == admin_account.email  # unchanged until verified
    done = client.post(
        "/v1/auth/mfa-verifications",
        json={"challenge_id": started.json()["challenge_id"], "code": latest_code(new_email)},
    )
    assert done.status_code == 204
    assert client.get("/v1/me").json()["email"] == new_email


@pytest.mark.req("REQ-010")
@pytest.mark.spec("SPEC-001")
def test_req010_c2_changes_password(
    client: httpx.Client, admin_account: Account, client_factory: Callable[[], httpx.Client]
) -> None:
    """REQ-010 criterion 2: WHEN a user changes their password THE SYSTEM SHALL require the current password and end their other sessions."""
    other = client_factory()
    assert sign_in(client, admin_account).status_code == 200
    assert sign_in(other, admin_account).status_code == 200
    wrong = client.put("/v1/me/password", json={"current_password": "not my password", "new_password": NEW_PASSWORD})
    assert wrong.status_code == 422
    changed = client.put(
        "/v1/me/password", json={"current_password": admin_account.password, "new_password": NEW_PASSWORD}
    )
    assert changed.status_code == 204
    assert client.get("/v1/me").status_code == 200  # this session stays
    assert other.get("/v1/me").status_code == 401  # other sessions end
    before = len(emails_to(admin_account.email))
    assert sign_in(client_factory(), replace(admin_account, password=NEW_PASSWORD)).status_code == 200
    assert len(emails_to(admin_account.email)) > before


@pytest.mark.req("REQ-010")
@pytest.mark.spec("SPEC-001")
def test_req010_c3_sets_preferred_time_zone_iana_name(client: httpx.Client, admin_account: Account) -> None:
    """REQ-010 criterion 3: WHEN a user sets a preferred time zone (an IANA name such as `America/Edmonton`) THE SYSTEM SHALL show all times to that user in that zone, while storing and exchanging them in UTC."""
    assert sign_in(client, admin_account).status_code == 200
    assert client.patch("/v1/me", json={"timezone": "Not/AZone"}).status_code == 422
    updated = client.patch("/v1/me", json={"timezone": "America/Toronto"})
    assert updated.status_code == 200
    me = client.get("/v1/me").json()
    assert me["timezone"] == "America/Toronto"  # the zone the web app formats times in
    for stamp in (me["created_at"], me["last_login_at"]):
        assert stamp.endswith("Z") and len(stamp) == 24  # exchanged in UTC with milliseconds


@pytest.mark.req("REQ-010")
@pytest.mark.spec("SPEC-001")
def test_req010_c4_not_chosen_time_zone(base_url: str, client: httpx.Client, admin_account: Account) -> None:
    """REQ-010 criterion 4: WHEN a user has not chosen a time zone THE SYSTEM SHALL use the household time zone (default `America/Edmonton`, UTC-06:00 year-round since 2026-11-01)."""
    member = create_account(base_url, admin_account, "member", "kid")
    assert sign_in(client, member).status_code == 200
    me = client.get("/v1/me").json()
    assert me["timezone"] is None
    assert me["household_timezone"] == "America/Edmonton"
