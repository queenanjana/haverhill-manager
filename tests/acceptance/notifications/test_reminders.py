"""Acceptance tests for REQ-018 (SPEC-001): one test per acceptance criterion. Reminders go out on the worker's
minute ticks, so these tests wait in real time."""

from datetime import UTC, datetime, timedelta

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    agenda,
    create_item,
    create_member,
    emails_after,
    in_hours,
    member_account,
    new_client,
    ntfy_messages,
    of_item,
    save_channels,
    sign_in,
    wait_for,
)

pending_delivery_log = pytest.mark.skip(
    reason="SPEC-001 not implemented (the failure record is read through the delivery log, SPEC-001-PHASE-08)"
)
SOON = 70 / 3600  # hours: just over a minute ahead, so the next tick queues it


def titled(address: str, since: datetime, title: str) -> list[dict[str, object]]:
    return [m for m in emails_after(address, since) if m["Subject"] == title]


@pytest.mark.req("REQ-018")
@pytest.mark.spec("SPEC-001")
def test_req018_c1_reminder_s_send_time_arrives_still(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-018 criterion 1: WHEN a reminder's send time arrives and it is still relevant (its task occurrence is pending, its event is not cancelled, or it is standalone and unacknowledged) THE SYSTEM SHALL send it on each channel the recipient has enabled within 60 seconds."""
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    since = datetime.now(UTC)
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        topic = c.post("/v1/me/ntfy-subscriptions", json={"platform": "ntfy_app"}).json()
        save_channels(c, ["email", "ntfy"])
    tag = member["id"][-6:]
    start = in_hours(SOON)
    create_item(admin_client, type="reminder", title=f"Water {tag}", start_at=start, assignee_member_ids=[member["id"]])
    done_task = create_item(
        admin_client, type="task", title=f"Dishes {tag}", start_at=start, assignee_member_ids=[member["id"]]
    )
    cancelled = create_item(
        admin_client, type="event", title=f"Lesson {tag}", start_at=start, assignee_member_ids=[member["id"]],
        reminders=[{"offset_minutes": 0}],
    )  # fmt: skip
    rows = agenda(admin_client, member_id=member["id"])
    task_occurrence, event_occurrence = of_item(rows, done_task["id"])[0], of_item(rows, cancelled["id"])[0]
    assert admin_client.post(f"/v1/occurrences/{task_occurrence['id']}/completions", json={}).status_code == 201
    assert (
        admin_client.post(f"/v1/occurrences/{event_occurrence['id']}/cancellations", json={"reason": "x"}).status_code
        == 201
    )
    email = wait_for(lambda: titled(kid.email, since, f"Water {tag}"))[0]
    sent = datetime.fromisoformat(str(email["Created"]).replace("Z", "+00:00"))
    assert sent - datetime.fromisoformat(start) <= timedelta(seconds=60)
    pushed = wait_for(lambda: [m for m in ntfy_messages(topic["subscribe_url"]) if m.get("title") == f"Water {tag}"])
    assert pushed
    wait_for(lambda: datetime.now(UTC) > datetime.fromisoformat(start) + timedelta(seconds=75), timeout=120)
    assert titled(kid.email, since, f"Dishes {tag}") == [] and titled(kid.email, since, f"Lesson {tag}") == []


@pytest.mark.req("REQ-018")
@pytest.mark.spec("SPEC-001")
def test_req018_c2_reminder_repeat_every_minutes(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-018 criterion 2: WHEN a reminder has `repeat_every_minutes` THE SYSTEM SHALL repeat it until its task is completed or skipped, it is acknowledged, or `repeat_max` is reached."""
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    since = datetime.now(UTC)
    tag = member["id"][-6:]
    start = in_hours(SOON)
    create_item(
        admin_client, type="reminder", title=f"Stretch {tag}", start_at=start, repeat_every_minutes=1, repeat_max=1,
        assignee_member_ids=[member["id"]],
    )  # fmt: skip
    acked = create_item(
        admin_client, type="reminder", title=f"Call Ana {tag}", start_at=start, repeat_every_minutes=1, repeat_max=5,
        assignee_member_ids=[member["id"]],
    )  # fmt: skip
    task = create_item(
        admin_client, type="task", title=f"Homework {tag}", start_at=start, assignee_member_ids=[member["id"]],
        reminders=[{"offset_minutes": 0, "repeat_every_minutes": 1, "repeat_max": 5}],
    )  # fmt: skip
    wait_for(lambda: titled(kid.email, since, f"Call Ana {tag}"))
    rows = agenda(admin_client, member_id=member["id"])
    ack = admin_client.post(f"/v1/occurrences/{of_item(rows, acked['id'])[0]['id']}/acknowledgements", json={})
    assert ack.status_code == 201
    wait_for(lambda: titled(kid.email, since, f"Homework {tag}"))
    assert (
        admin_client.post(f"/v1/occurrences/{of_item(rows, task['id'])[0]['id']}/completions", json={}).status_code
        == 201
    )
    wait_for(lambda: len(titled(kid.email, since, f"Stretch {tag}")) >= 2)
    wait_for(lambda: datetime.now(UTC) > datetime.fromisoformat(start) + timedelta(minutes=3, seconds=30), timeout=240)
    assert len(titled(kid.email, since, f"Stretch {tag}")) == 2  # the first send and one repeat
    assert len(titled(kid.email, since, f"Call Ana {tag}")) <= 2
    assert len(titled(kid.email, since, f"Homework {tag}")) <= 2


@pytest.mark.req("REQ-018")
@pending_delivery_log
def test_req018_c3_delivery_fails() -> None:
    """REQ-018 criterion 3: WHEN a delivery fails THE SYSTEM SHALL retry up to 3 times with backoff and record the failure."""
    raise NotImplementedError
