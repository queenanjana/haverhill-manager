"""Acceptance tests for REQ-025 (SPEC-001): one test per acceptance criterion."""

import httpx
import pytest

from tests.acceptance.conftest import Account, create_account, new_client, sign_in, start_sign_in


@pytest.mark.req("REQ-025")
@pytest.mark.spec("SPEC-001")
def test_req025_c1_administrator_disables(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-025 criterion 1: WHEN an administrator disables a user THE SYSTEM SHALL end the user's sessions and refuse their sign-in."""
    parent = create_account(base_url, admin_account, "guardian", "mom")
    with new_client(base_url) as theirs:
        assert sign_in(theirs, parent).status_code == 200
        assert theirs.get("/v1/me").status_code == 200
        changed = admin_client.patch(f"/v1/admin/users/{parent.user_id}", json={"status": "disabled"})
        assert changed.status_code == 200, changed.text
        assert changed.json()["status"] == "disabled"
        assert theirs.get("/v1/me").status_code == 401
    with new_client(base_url) as again:
        refused = start_sign_in(again, parent)
        assert refused.status_code == 401
        assert refused.headers["Content-Type"].startswith("application/problem+json")


@pytest.mark.req("REQ-025")
@pytest.mark.spec("SPEC-001")
def test_req025_c2_administrator_would_remove_last_active_administrator(
    admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-025 criterion 2: WHEN an administrator would remove the last active administrator THE SYSTEM SHALL respond 409."""
    users = admin_client.get("/v1/admin/users", params={"status": "active", "page_size": "200"}).json()["data"]
    others = [u["id"] for u in users if u["role"] == "admin" and u["id"] != admin_account.user_id]
    try:
        for user_id in others:  # leave this test's administrator as the only active one
            response = admin_client.patch(f"/v1/admin/users/{user_id}", json={"status": "disabled"})
            assert response.status_code == 200, response.text
        for change in ({"role": "guardian"}, {"status": "disabled"}):
            response = admin_client.patch(f"/v1/admin/users/{admin_account.user_id}", json=change)
            assert response.status_code == 409, response.text
            assert response.headers["Content-Type"].startswith("application/problem+json")
        assert admin_client.get("/v1/me").json()["role"] == "admin"
    finally:
        for user_id in others:
            admin_client.patch(f"/v1/admin/users/{user_id}", json={"status": "active"})
