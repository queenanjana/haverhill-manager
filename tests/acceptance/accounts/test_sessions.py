"""Acceptance tests for REQ-005 (SPEC-001): one test per acceptance criterion."""

from collections.abc import Callable

import httpx
import pytest

from tests.acceptance.conftest import Account, set_clock, sign_in

DAY = 86400


@pytest.mark.req("REQ-005")
@pytest.mark.spec("SPEC-001")
def test_req005_c1_session_idle_14_days_30_days(
    base_url: str, client_factory: Callable[[], httpx.Client], admin_account: Account
) -> None:
    """REQ-005 criterion 1: WHEN a session is idle for 14 days or is 30 days old THE SYSTEM SHALL end it, so every user signs in fully at least every 30 days."""
    idle = client_factory()
    assert sign_in(idle, admin_account).status_code == 200
    set_clock(base_url, 14 * DAY + 60)
    assert idle.get("/v1/me").status_code == 401

    set_clock(base_url, 0)
    active = client_factory()
    assert sign_in(active, admin_account).status_code == 200
    for day in (10, 20, 29):  # used every 10 days: never idle for 14
        set_clock(base_url, day * DAY)
        assert active.get("/v1/me").status_code == 200
    set_clock(base_url, 30 * DAY + 60)
    assert active.get("/v1/me").status_code == 401


@pytest.mark.req("REQ-005")
@pytest.mark.spec("SPEC-001")
def test_req005_c2_signs_out(client: httpx.Client, admin_account: Account) -> None:
    """REQ-005 criterion 2: WHEN a user signs out THE SYSTEM SHALL end the session and respond 204."""
    assert sign_in(client, admin_account).status_code == 200
    response = client.delete("/v1/auth/sessions/current")
    assert response.status_code == 204
    assert client.get("/v1/auth/sessions/current").status_code == 401


@pytest.mark.req("REQ-005")
@pytest.mark.spec("SPEC-001")
def test_req005_c3_request_without_valid_session_reaches_protected(client: httpx.Client) -> None:
    """REQ-005 criterion 3: WHEN a request without a valid session reaches a protected endpoint THE SYSTEM SHALL respond 401."""
    for path in ("/v1/me", "/v1/auth/sessions/current"):
        response = client.get(path)
        assert response.status_code == 401, path
        assert response.headers["content-type"].startswith("application/problem+json")
    client.cookies.set("hvh_session", "forged-session-key")
    assert client.get("/v1/me").status_code == 401
