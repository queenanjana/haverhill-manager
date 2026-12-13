"""Acceptance tests for REQ-016 (SPEC-001): one test per acceptance criterion."""

# Change history
# 2026-12-13T12:15:00.000Z SPEC-002 (REQ-016): test bug, the app behaves as documented: the task_occurrence helper passed start_at twice (TypeError) in c3 and c4; callers now override its defaults.
#   Approved by: 223433117+queenanjana@users.noreply.github.com (chat, 2026-12-13T12:09:38.000Z).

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


def task_occurrence(c: httpx.Client, member_id: str, **fields: object) -> tuple[dict[str, object], dict[str, object]]:
    defaults: dict[str, object] = {"type": "task", "title": "Chore", "start_at": in_hours(2)}
    task = create_item(c, **(defaults | {"assignee_member_ids": [member_id]} | fields))
    return task, of_item(agenda(c, member_id=member_id), str(task["id"]))[0]


@pytest.mark.req("REQ-016")
@pytest.mark.spec("SPEC-001")
def test_req016_c1_allowed_completes_task_occurrence(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-016 criterion 1: WHEN an allowed user completes a task occurrence THE SYSTEM SHALL record who completed it and when, and stop its reminders."""
    own = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, own["id"])
    task, occurrence = task_occurrence(admin_client, own["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        done = c.post(f"/v1/occurrences/{occurrence['id']}/completions", json={"note": "Done!"})
        assert done.status_code == 201
        body = done.json()
        assert body["status"] == "done" and body["completed_by"] == kid.user_id and body["completed_at"]
    reminder = of_item(agenda(admin_client, member_id=own["id"]), task["reminders"][0]["id"])[0]  # type: ignore[index]
    assert reminder["status"] != "pending"


@pytest.mark.req("REQ-016")
@pytest.mark.spec("SPEC-001")
def test_req016_c2_skips_task_occurrence_reason(admin_client: httpx.Client) -> None:
    """REQ-016 criterion 2: WHEN a user skips a task occurrence with a reason THE SYSTEM SHALL mark it `skipped`."""
    member = create_member(admin_client, "Maya")
    _, occurrence = task_occurrence(admin_client, member["id"])
    skipped = admin_client.post(f"/v1/occurrences/{occurrence['id']}/skips", json={"reason": "Away at grandma's"})
    assert skipped.status_code == 201
    assert skipped.json()["status"] == "skipped" and skipped.json()["skip_reason"] == "Away at grandma's"


@pytest.mark.req("REQ-016")
@pytest.mark.spec("SPEC-001")
def test_req016_c3_completion_undone_within_24_hours(admin_client: httpx.Client) -> None:
    """REQ-016 criterion 3: WHEN a completion is undone within 24 hours THE SYSTEM SHALL return the occurrence to `pending` or `missed`."""
    member = create_member(admin_client, "Maya")
    _, upcoming = task_occurrence(admin_client, member["id"])
    _, overdue = task_occurrence(admin_client, member["id"], start_at=in_hours(-5), grace_minutes=0)
    for occurrence, expected in ((upcoming, "pending"), (overdue, "missed")):
        assert admin_client.post(f"/v1/occurrences/{occurrence['id']}/completions", json={}).status_code == 201
        assert admin_client.delete(f"/v1/occurrences/{occurrence['id']}/completions/current").status_code == 204
        assert admin_client.get(f"/v1/occurrences/{occurrence['id']}").json()["status"] == expected


@pytest.mark.req("REQ-016")
@pytest.mark.spec("SPEC-001")
def test_req016_c4_single_occurrence_rescheduled(admin_client: httpx.Client) -> None:
    """REQ-016 criterion 4: WHEN a single occurrence is rescheduled THE SYSTEM SHALL move it, and for a task its linked event and reminders, without changing the series."""
    member = create_member(admin_client, "Maya")
    start = in_hours(2)
    task, occurrence = task_occurrence(admin_client, member["id"], start_at=start, reminders=[{"offset_minutes": 0}])
    current = admin_client.get(f"/v1/occurrences/{occurrence['id']}")
    new_time = in_hours(6)
    moved = admin_client.patch(
        f"/v1/occurrences/{occurrence['id']}",
        json={"scheduled_at": new_time},
        headers={"If-Match": current.headers["etag"]},
    )
    assert moved.status_code == 200 and moved.json()["scheduled_at"] == new_time and moved.json()["is_exception"]
    rows = agenda(admin_client, member_id=member["id"])
    assert of_item(rows, str(task["linked_event_id"]))[0]["scheduled_at"] == new_time
    assert of_item(rows, task["reminders"][0]["id"])[0]["scheduled_at"] == new_time  # type: ignore[index]
    assert admin_client.get(f"/v1/items/{task['id']}").json()["start_at"] == start  # the series is unchanged


@pytest.mark.req("REQ-016")
@pytest.mark.spec("SPEC-001")
def test_req016_c5_someone_tries_complete_event_reminder_occurrence(admin_client: httpx.Client) -> None:
    """REQ-016 criterion 5: WHEN someone tries to complete an event or reminder occurrence THE SYSTEM SHALL respond 422."""
    member = create_member(admin_client, "Maya")
    for kind in ("event", "reminder"):
        item = create_item(
            admin_client, type=kind, title=kind, start_at=in_hours(3), assignee_member_ids=[member["id"]]
        )
        occurrence = of_item(agenda(admin_client, member_id=member["id"]), item["id"])[0]
        response = admin_client.post(f"/v1/occurrences/{occurrence['id']}/completions", json={})
        assert response.status_code == 422, kind
