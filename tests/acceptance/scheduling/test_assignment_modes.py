"""Acceptance tests for REQ-014 (SPEC-001): one test per acceptance criterion."""

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    agenda,
    create_item,
    create_member,
    in_hours,
    member_account,
    new_client,
    of_item,
    sign_in,
)


@pytest.mark.req("REQ-014")
@pytest.mark.spec("SPEC-001")
def test_req014_c1_task_uses_rotate(admin_client: httpx.Client) -> None:
    """REQ-014 criterion 1: WHEN a task uses `rotate` THE SYSTEM SHALL assign successive occurrences to the next assignee in order."""
    maya, sam, ana = (create_member(admin_client, n) for n in ("Maya", "Sam", "Ana"))
    task = create_item(
        admin_client, type="task", title="Take out the bins", start_at=in_hours(1), rrule="FREQ=DAILY",
        assignment_mode="rotate", assignee_member_ids=[sam["id"], maya["id"], ana["id"]],
    )  # fmt: skip
    rows = sorted(of_item(agenda(admin_client, hours_ahead=24 * 6), task["id"]), key=lambda o: o["scheduled_at"])
    assert [o["member"]["id"] for o in rows[:6]] == [sam["id"], maya["id"], ana["id"]] * 2


@pytest.mark.req("REQ-014")
@pytest.mark.spec("SPEC-001")
def test_req014_c2_task_uses_one_assignee_completes(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-014 criterion 2: WHEN a task uses `any` and one assignee completes it THE SYSTEM SHALL mark it done for all."""
    maya, sam = create_member(admin_client, "Maya"), create_member(admin_client, "Sam")
    task = create_item(
        admin_client, type="task", title="Feed the dog", start_at=in_hours(1), assignment_mode="any",
        assignee_member_ids=[maya["id"], sam["id"]],
    )  # fmt: skip
    maya_kid = member_account(base_url, admin_account, maya["id"], "maya")
    sam_kid = member_account(base_url, admin_account, sam["id"], "sam")
    with new_client(base_url) as c:
        assert sign_in(c, maya_kid).status_code == 200
        shared = of_item(agenda(c), task["id"])
        assert len(shared) == 1
        assert c.post(f"/v1/occurrences/{shared[0]['id']}/completions", json={}).status_code == 201
    with new_client(base_url) as c:
        assert sign_in(c, sam_kid).status_code == 200
        assert [o["status"] for o in of_item(agenda(c), task["id"])] == ["done"]
    assert [o["status"] for o in of_item(agenda(admin_client, member_id=sam["id"]), task["id"])] == ["done"]
