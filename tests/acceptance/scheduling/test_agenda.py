"""Acceptance tests for REQ-015 (SPEC-001): one test per acceptance criterion."""

import httpx
import pytest

from tests.acceptance.conftest import agenda, create_item, create_member, in_hours, of_item, set_clock

MINUTE = 60


@pytest.mark.req("REQ-015")
@pytest.mark.spec("SPEC-001")
def test_req015_c1_requests_occurrences_range(admin_client: httpx.Client) -> None:
    """REQ-015 criterion 1: WHEN a user requests occurrences for a range THE SYSTEM SHALL return those they may see, ordered by time, paginated by cursor."""
    member = create_member(admin_client, "Maya")
    for hours in (30, 10, 20, 40):
        create_item(
            admin_client,
            type="reminder",
            title=f"At {hours}h",
            start_at=in_hours(hours),
            assignee_member_ids=[member["id"]],
        )
    create_item(
        admin_client, type="reminder", title="Outside", start_at=in_hours(100), assignee_member_ids=[member["id"]]
    )
    params = {"from": in_hours(5), "to": in_hours(50), "member_id": member["id"], "page_size": "3"}
    first = admin_client.get("/v1/occurrences", params=params).json()
    assert first["has_more"] is True and len(first["data"]) == 3 and first["next_cursor"]
    second = admin_client.get("/v1/occurrences", params=params | {"cursor": first["next_cursor"]}).json()
    assert second["has_more"] is False
    titles = [o["item"]["title"] for o in first["data"] + second["data"]]
    assert titles == ["At 10h", "At 20h", "At 30h", "At 40h"]
    stamps = [o["scheduled_at"] for o in first["data"] + second["data"]]
    assert stamps == sorted(stamps)


@pytest.mark.req("REQ-015")
@pytest.mark.spec("SPEC-001")
def test_req015_c2_task_occurrence_still_pending_after_due(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-015 criterion 2: WHEN a task occurrence is still pending after its due time plus the task's grace period THE SYSTEM SHALL mark it `missed`."""
    member = create_member(admin_client, "Maya")
    task = create_item(
        admin_client, type="task", title="Dishes", start_at=in_hours(1), grace_minutes=30,
        assignee_member_ids=[member["id"]],
    )  # fmt: skip
    set_clock(base_url, 80 * MINUTE)  # due + 20 minutes: inside the grace period
    assert of_item(agenda(admin_client, member_id=member["id"]), task["id"])[0]["status"] == "pending"
    set_clock(base_url, 100 * MINUTE)  # due + 40 minutes: past the grace period
    assert of_item(agenda(admin_client, member_id=member["id"]), task["id"])[0]["status"] == "missed"
