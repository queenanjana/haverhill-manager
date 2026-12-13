"""Acceptance tests for REQ-007 (SPEC-001): one test per acceptance criterion."""

import httpx
import pytest

from tests.acceptance.conftest import Account, create_account, sign_in

pending = pytest.mark.skip(reason="SPEC-001 not implemented (needs SPEC-001-PHASE-03 members and occurrences)")


@pytest.mark.req("REQ-007")
@pending
def test_req007_c1_requests_object_outside_role_s_access() -> None:
    """REQ-007 criterion 1: WHEN a user requests an object outside their role's access THE SYSTEM SHALL respond 404 for reads and 403 for writes to objects they can see."""
    raise NotImplementedError


@pytest.mark.req("REQ-007")
@pending
def test_req007_c2_member_requests_occurrences() -> None:
    """REQ-007 criterion 2: WHEN a `member` requests occurrences THE SYSTEM SHALL return only those assigned to their own member profile or to members they watch."""
    raise NotImplementedError


@pytest.mark.req("REQ-007")
@pytest.mark.spec("SPEC-001")
@pytest.mark.parametrize("role", ["guardian", "member"])
def test_req007_c3_non_admin_requests_v1_admin_endpoint(
    base_url: str, client: httpx.Client, admin_account: Account, role: str
) -> None:
    """REQ-007 criterion 3: WHEN a non-admin requests any `/v1/admin/` endpoint THE SYSTEM SHALL respond 403."""
    user = create_account(base_url, admin_account, role, role)
    assert sign_in(client, user).status_code == 200
    for method, path in [
        ("GET", "/v1/admin/users"),
        ("GET", "/v1/admin/settings"),
        ("PATCH", "/v1/admin/settings"),
        ("GET", "/v1/admin/audit-events"),
        ("POST", "/v1/admin/backups"),
    ]:
        response = client.request(method, path, json={} if method != "GET" else None)
        assert response.status_code == 403, f"{method} {path}: {response.status_code}"
