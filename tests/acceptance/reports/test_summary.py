"""Acceptance tests for REQ-023 (SPEC-001): one test per acceptance criterion."""

# Change history
# 2026-12-13T12:15:00.000Z SPEC-002 (REQ-023): test bug, the app behaves as documented: c1 failed before noon household time because past_task (conftest) looked only 1 h ahead for today's noon task; now 24 h; and it back-dated
#   that completion to noon, which before noon is in the future (422); it now completes it at the current time.
#   No assertion changed.
#   Approved by: 223433117+queenanjana@users.noreply.github.com (chat, 2026-12-13T12:09:38.000Z).

import httpx
import pytest

from tests.acceptance.conftest import complete, create_item, create_member, in_hours, local_day, local_noon, past_task


@pytest.mark.req("REQ-023")
@pytest.mark.spec("SPEC-001")
def test_req023_c1_summary_requested(admin_client: httpx.Client) -> None:
    """REQ-023 criterion 1: WHEN a summary is requested THE SYSTEM SHALL return per member: due today, done today, current streak and best streak."""
    maya = create_member(admin_client, "Maya")
    for days_ago in (3, 2, 1):  # one task done three days running
        complete(admin_client, past_task(admin_client, maya["id"], days_ago, "Bed"))
    done_today = past_task(admin_client, maya["id"], 0, "Teeth")
    complete(admin_client, done_today, completed_at=in_hours(0))  # noon may still be ahead: done now
    create_item(admin_client, type="task", title="Homework", start_at=local_noon(0), assignee_member_ids=[maya["id"]])
    body = admin_client.get("/v1/reports/summary", params={"date": local_day(0)})
    assert body.status_code == 200, body.text
    assert body.json()["date"] == local_day(0)
    row = next(m for m in body.json()["members"] if m["member_id"] == maya["id"])
    assert row["due_today"] == 2 and row["done_today"] == 1
    assert row["best_current_streak"] >= 1 and row["best_streak"] >= row["best_current_streak"]
    streaks = admin_client.get("/v1/reports/streaks", params={"member_id": maya["id"]}).json()["data"]
    assert {(s["item_title"], s["current_streak"], s["best_streak"]) for s in streaks} >= {("Teeth", 1, 1)}
