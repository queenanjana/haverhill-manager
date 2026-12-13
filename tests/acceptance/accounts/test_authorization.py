"""Acceptance tests for REQ-007 (SPEC-001): one test per acceptance criterion."""

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    agenda,
    create_account,
    create_item,
    create_member,
    in_hours,
    member_account,
    new_client,
    sign_in,
)


@pytest.mark.req("REQ-007")
@pytest.mark.spec("SPEC-001")
def test_req007_c1_requests_object_outside_role_s_access(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-007 criterion 1: WHEN a user requests an object outside their role's access THE SYSTEM SHALL respond 404 for reads and 403 for writes to objects they can see."""
    own, sibling = create_member(admin_client, "Maya"), create_member(admin_client, "Sam")
    hidden = create_item(
        admin_client, type="task", title="Sam's", start_at=in_hours(2), assignee_member_ids=[sibling["id"]]
    )
    visible = create_item(
        admin_client, type="task", title="Maya's", start_at=in_hours(2), assignee_member_ids=[own["id"]]
    )
    kid = member_account(base_url, admin_account, own["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        assert c.get(f"/v1/items/{hidden['id']}").status_code == 404
        assert c.get(f"/v1/members/{sibling['id']}").status_code == 404
        assert c.get(f"/v1/items/{visible['id']}").status_code == 200
        write = c.patch(f"/v1/items/{visible['id']}", json={"title": "Mine now"}, headers={"If-Match": '"1"'})
        assert write.status_code == 403
        assert c.patch(f"/v1/members/{own['id']}", json={"display_name": "X"}).status_code == 403


@pytest.mark.req("REQ-007")
@pytest.mark.spec("SPEC-001")
def test_req007_c2_member_requests_occurrences(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-007 criterion 2: WHEN a `member` requests occurrences THE SYSTEM SHALL return only those assigned to their own member profile or to members they watch."""
    own, watched, other = (create_member(admin_client, n) for n in ("Maya", "Baby", "Sam"))
    kid = member_account(base_url, admin_account, own["id"])
    assert (
        admin_client.patch(f"/v1/members/{watched['id']}", json={"watcher_user_ids": [kid.user_id]}).status_code == 200
    )
    for member in (own, watched, other):
        create_item(
            admin_client, type="reminder", title=member["id"], start_at=in_hours(2), assignee_member_ids=[member["id"]]
        )
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        seen = {o["member"]["id"] for o in agenda(c)}
    assert seen == {own["id"], watched["id"]}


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
