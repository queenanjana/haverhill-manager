"""Acceptance tests for REQ-009 (SPEC-001): one test per acceptance criterion."""

import httpx
import pytest

from tests.acceptance.conftest import Account, start_sign_in, unique_email


@pytest.mark.req("REQ-009")
@pytest.mark.spec("SPEC-001")
def test_req009_c1_identifier_address_exceeds_10_failed_sign(client: httpx.Client, admin_account: Account) -> None:
    """REQ-009 criterion 1: WHEN an identifier or address exceeds 10 failed sign-ins in 15 minutes THE SYSTEM SHALL respond 429 with `Retry-After`."""
    for _ in range(10):
        failed = client.post("/v1/auth/sessions", json={"identifier": admin_account.email, "password": "wrong guess"})
        assert failed.status_code == 401
    blocked = start_sign_in(client, admin_account)  # even the right password
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0

    client.delete("/v1/test-hooks/throttles")
    for _ in range(10):  # ten different identifiers from one address
        client.post("/v1/auth/sessions", json={"identifier": unique_email("guess"), "password": "wrong guess"})
    by_address = client.post("/v1/auth/sessions", json={"identifier": unique_email("next"), "password": "x"})
    assert by_address.status_code == 429 and by_address.headers.get("Retry-After")


@pytest.mark.req("REQ-009")
@pytest.mark.spec("SPEC-001")
def test_req009_c2_more_5_codes_requested_one_hour(client: httpx.Client, admin_account: Account) -> None:
    """REQ-009 criterion 2: WHEN more than 5 codes are requested for one user in an hour THE SYSTEM SHALL respond 429."""
    # Setting up the account already sent one code; four more password steps reach five.
    for _ in range(4):
        assert start_sign_in(client, admin_account).status_code == 202
    assert start_sign_in(client, admin_account).status_code == 429
