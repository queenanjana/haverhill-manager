"""Acceptance tests for REQ-038 (SPEC-001): one test per acceptance criterion, through the API.

Each test works on household-local days or a week still ahead, moves the staging clock past their end and waits for
the every-minute rewards job (see conftest.py).
"""

from datetime import timedelta

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    complete,
    create_item,
    create_member,
    member_account,
    new_client,
    sign_in,
    stamp,
)
from tests.acceptance.rewards.conftest import (
    at,
    future_task,
    ledger,
    local_today,
    move_clock_to,
    next_monday,
    one_more_cycle,
    wait_for_entry,
)


@pytest.mark.req("REQ-038")
@pytest.mark.spec("SPEC-001")
def test_req038_c1_household_local_day_ends_every_counting(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-038 criterion 1: WHEN a household-local day ends and every counting task occurrence due that day for a member was done that day THE SYSTEM SHALL add the daily reward (default +10) to that member's points."""
    maya = create_member(admin_client, "Maya")["id"]
    day = local_today() + timedelta(days=1)
    first, second = future_task(admin_client, maya, day), future_task(admin_client, maya, day, "Bins")
    move_clock_to(base_url, at(day, 12))
    complete(admin_client, first)
    complete(admin_client, second)
    move_clock_to(base_url, at(day + timedelta(days=1), 0, 30))
    entry = wait_for_entry(admin_client, maya, "daily_reward", day)
    assert (entry["points"], entry["period_end"], entry["created_by"]) == (10, day.isoformat(), None)


@pytest.mark.req("REQ-038")
@pytest.mark.spec("SPEC-001")
def test_req038_c2_household_local_week_monday_sunday_ends(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-038 criterion 2: WHEN a household-local week (Monday to Sunday) ends and every counting task occurrence due that week for a member is done THE SYSTEM SHALL add the weekly reward (default +20)."""
    maya = create_member(admin_client, "Maya")["id"]
    monday = next_monday()
    on_time = future_task(admin_client, maya, monday + timedelta(days=1))
    late = future_task(admin_client, maya, monday + timedelta(days=3), "Bins")
    move_clock_to(base_url, at(monday + timedelta(days=4), 12))
    complete(admin_client, on_time)
    complete(admin_client, late, completed_at=stamp(at(monday + timedelta(days=4), 11)))  # late still counts
    move_clock_to(base_url, at(monday + timedelta(days=7), 0, 30))
    entry = wait_for_entry(admin_client, maya, "weekly_reward", monday)
    assert (entry["points"], entry["period_end"]) == (20, (monday + timedelta(days=6)).isoformat())
    assert ledger(admin_client, maya, "missed_penalty") == []


@pytest.mark.req("REQ-038")
@pytest.mark.spec("SPEC-001")
def test_req038_c3_week_ends(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-038 criterion 3: WHEN a week ends THE SYSTEM SHALL subtract the missed penalty (default 5) for each counting task occurrence of that member still `missed` or `pending`."""
    sam = create_member(admin_client, "Sam")["id"]
    monday = next_monday()
    done = future_task(admin_client, sam, monday + timedelta(days=1))
    missed = future_task(admin_client, sam, monday + timedelta(days=2), "Unload dishwasher")
    sunday_night = stamp(at(monday + timedelta(days=6), 23, 30))
    create_item(admin_client, type="task", title="Feed the fish", start_at=sunday_night, assignee_member_ids=[sam])
    move_clock_to(base_url, at(monday + timedelta(days=4), 12))
    complete(admin_client, done)
    move_clock_to(base_url, at(monday + timedelta(days=7), 0, 30))  # Sunday's 23:30 task is still pending
    entry = wait_for_entry(admin_client, sam, "missed_penalty", monday)
    assert entry["points"] == -10
    assert missed["id"] in entry["occurrence_ids"] and len(entry["occurrence_ids"]) == 2
    assert "Unload dishwasher" in entry["note"] and "Feed the fish" in entry["note"]
    assert ledger(admin_client, sam, "weekly_reward") == []


@pytest.mark.req("REQ-038")
@pytest.mark.req("REQ-041")
@pytest.mark.spec("SPEC-001")
def test_req038_c4_member_had_no_counting_task_occurrences(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-038 criterion 4: WHEN a member had no counting task occurrences in a day or week THE SYSTEM SHALL award nothing for that period."""
    idle = create_member(admin_client, "Idle")["id"]
    busy = create_member(admin_client, "Busy")["id"]
    monday = next_monday()
    tuesday = monday + timedelta(days=1)
    create_item(admin_client, type="event", title="Piano lesson", start_at=stamp(at(tuesday, 16)),
                assignee_member_ids=[idle])  # fmt: skip
    create_item(admin_client, type="reminder", title="Pack the bag", start_at=stamp(at(tuesday, 7)),
                assignee_member_ids=[idle])  # fmt: skip
    future_task(admin_client, idle, tuesday, "Tidy up", counts_for_rewards=False)  # missed, but it does not count
    control = future_task(admin_client, busy, tuesday)
    move_clock_to(base_url, at(tuesday, 12))
    complete(admin_client, control)
    move_clock_to(base_url, at(monday + timedelta(days=7), 0, 30))
    wait_for_entry(admin_client, busy, "weekly_reward", monday)  # the week has been evaluated
    one_more_cycle()
    assert ledger(admin_client, idle) == []


@pytest.mark.req("REQ-038")
@pytest.mark.spec("SPEC-001")
def test_req038_c5_guardian_skips_task_occurrence(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-038 criterion 5: WHEN a guardian skips a task occurrence THE SYSTEM SHALL treat it as excused (not counted), and WHEN a member skips one THE SYSTEM SHALL treat it as not done."""
    excused = create_member(admin_client, "Excused")["id"]
    kid_member = create_member(admin_client, "Kid")["id"]
    kid = member_account(base_url, admin_account, kid_member)
    day = local_today() + timedelta(days=1)
    tasks = {who: (future_task(admin_client, who, day), future_task(admin_client, who, day, "Bins"))
             for who in (excused, kid_member)}  # fmt: skip
    move_clock_to(base_url, at(day, 12))
    complete(admin_client, tasks[excused][0])
    skipped = admin_client.post(f"/v1/occurrences/{tasks[excused][1]['id']}/skips", json={"reason": "At Grandma's"})
    assert skipped.status_code == 201, skipped.text
    complete(admin_client, tasks[kid_member][0])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        skipped = c.post(f"/v1/occurrences/{tasks[kid_member][1]['id']}/skips", json={"reason": "Did not feel like it"})
        assert skipped.status_code == 201, skipped.text
    move_clock_to(base_url, at(day + timedelta(days=1), 0, 30))
    assert wait_for_entry(admin_client, excused, "daily_reward", day)["points"] == 10
    one_more_cycle()
    assert ledger(admin_client, kid_member, "daily_reward") == []


@pytest.mark.req("REQ-038")
@pytest.mark.spec("SPEC-001")
def test_req038_c6_period_been_evaluated(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-038 criterion 6: WHEN a period has been evaluated THE SYSTEM SHALL not evaluate it again, so later completions do not change its points."""
    late = create_member(admin_client, "Late")["id"]
    control = create_member(admin_client, "Control")["id"]
    day = local_today() + timedelta(days=1)
    unfinished = future_task(admin_client, late, day)
    finished = future_task(admin_client, control, day)
    move_clock_to(base_url, at(day, 12))
    complete(admin_client, finished)
    move_clock_to(base_url, at(day + timedelta(days=1), 0, 30))
    wait_for_entry(admin_client, control, "daily_reward", day)  # the day has been evaluated
    complete(admin_client, unfinished)  # back-dated to its own time, as if done that day
    one_more_cycle()
    assert ledger(admin_client, late, "daily_reward") == []
