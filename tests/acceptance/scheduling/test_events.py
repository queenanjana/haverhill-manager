"""Acceptance tests for REQ-041 (SPEC-001): one test per acceptance criterion."""

from datetime import datetime, timedelta

import httpx
import pytest

from tests.acceptance.conftest import (
    agenda,
    complete,
    create_item,
    create_member,
    in_hours,
    local_day,
    local_noon,
    of_item,
    stamp,
)
from tests.acceptance.rewards.conftest import (
    at,
    future_task,
    ledger,
    local_today,
    move_clock_to,
    one_more_cycle,
    wait_for_entry,
)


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
@pytest.mark.spec("SPEC-001")
def test_req041_c3_events_reported(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-041 criterion 3: WHEN events are reported THE SYSTEM SHALL exclude them from completion reports and rewards."""
    member = create_member(admin_client, "Maya")["id"]
    create_item(admin_client, type="event", title="Piano lesson", start_at=local_noon(2), assignee_member_ids=[member])
    query = {"from": local_day(3), "to": local_day(0), "interval": "day", "member_id": member}
    report = admin_client.get("/v1/reports/completion", params=query)
    assert report.status_code == 200, report.text
    assert all(b["due"] == 0 for s in report.json()["series"] for b in s["buckets"])

    control = create_member(admin_client, "Control")["id"]
    day = local_today() + timedelta(days=1)
    create_item(admin_client, type="event", title="Dentist", start_at=stamp(at(day, 10)), assignee_member_ids=[member])
    task = future_task(admin_client, control, day)
    move_clock_to(base_url, at(day, 12))
    complete(admin_client, task)
    move_clock_to(base_url, at(day + timedelta(days=1), 0, 30))
    wait_for_entry(admin_client, control, "daily_reward", day)  # the day has been evaluated
    one_more_cycle()
    assert ledger(admin_client, member) == []
