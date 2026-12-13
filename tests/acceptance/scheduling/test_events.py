"""Acceptance tests for REQ-041 (SPEC-001): one test per acceptance criterion."""

from datetime import datetime

import httpx
import pytest

from tests.acceptance.conftest import agenda, create_item, create_member, in_hours, of_item

pending_reports = pytest.mark.skip(reason="SPEC-001 not implemented (reports are SPEC-001-PHASE-07)")


@pytest.mark.req("REQ-041")
@pytest.mark.spec("SPEC-001")
def test_req041_c1_event_created_reminders(admin_client: httpx.Client) -> None:
    """REQ-041 criterion 1: WHEN an event is created with reminders THE SYSTEM SHALL create one linked reminder per entry, each at its offset before the event (e.g. 1 day, 1 hour)."""
    member = create_member(admin_client, "Maya")
    start = in_hours(50)
    event = create_item(
        admin_client, type="event", title="Violin lesson", start_at=start, duration_minutes=45,
        assignee_member_ids=[member["id"]], reminders=[{"offset_minutes": 1440}, {"offset_minutes": 60}],
    )  # fmt: skip
    assert sorted(r["offset_minutes"] for r in event["reminders"]) == [60, 1440]
    rows = agenda(admin_client, member_id=member["id"])
    for reminder in event["reminders"]:
        occurrence = of_item(rows, reminder["id"])
        assert len(occurrence) == 1
        before = datetime.fromisoformat(start) - datetime.fromisoformat(occurrence[0]["scheduled_at"])
        assert before.total_seconds() == reminder["offset_minutes"] * 60


@pytest.mark.req("REQ-041")
@pytest.mark.spec("SPEC-001")
def test_req041_c2_event_occurrence_cancelled(admin_client: httpx.Client) -> None:
    """REQ-041 criterion 2: WHEN an event occurrence is cancelled THE SYSTEM SHALL cancel its reminders for that occurrence."""
    member = create_member(admin_client, "Maya")
    event = create_item(
        admin_client, type="event", title="Lesson", start_at=in_hours(30), assignee_member_ids=[member["id"]],
        reminders=[{"offset_minutes": 60}],
    )  # fmt: skip
    occurrence = of_item(agenda(admin_client, member_id=member["id"]), event["id"])[0]
    cancelled = admin_client.post(f"/v1/occurrences/{occurrence['id']}/cancellations", json={"reason": "Teacher away"})
    assert cancelled.status_code == 201 and cancelled.json()["status"] == "cancelled"
    reminder = of_item(agenda(admin_client, member_id=member["id"]), event["reminders"][0]["id"])[0]
    assert reminder["status"] != "pending" and reminder["can_acknowledge"] is False


@pytest.mark.req("REQ-041")
@pending_reports
def test_req041_c3_events_reported() -> None:
    """REQ-041 criterion 3: WHEN events are reported THE SYSTEM SHALL exclude them from completion reports and rewards."""
    raise NotImplementedError
