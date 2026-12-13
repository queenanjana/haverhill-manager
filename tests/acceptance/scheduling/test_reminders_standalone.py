"""Acceptance tests for REQ-042 (SPEC-001): one test per acceptance criterion."""

import httpx
import pytest

from tests.acceptance.conftest import agenda, create_item, create_member, in_hours, of_item, set_clock

pending_notifications = pytest.mark.skip(reason="SPEC-001 not implemented (reminder delivery is SPEC-001-PHASE-05)")
HOUR = 3600


@pytest.mark.req("REQ-042")
@pending_notifications
def test_req042_c1_standalone_reminder_s_time_arrives() -> None:
    """REQ-042 criterion 1: WHEN a standalone reminder's time arrives THE SYSTEM SHALL notify its member on their channels."""
    raise NotImplementedError


@pytest.mark.req("REQ-042")
@pytest.mark.spec("SPEC-001")
def test_req042_c2_member_acknowledges(admin_client: httpx.Client) -> None:
    """REQ-042 criterion 2: WHEN the member acknowledges it THE SYSTEM SHALL stop repeats for that occurrence and mark it `acknowledged`."""
    member = create_member(admin_client, "Maya")
    reminder = create_item(
        admin_client, type="reminder", title="Call Sam", start_at=in_hours(1), repeat_every_minutes=15, repeat_max=3,
        assignee_member_ids=[member["id"]],
    )  # fmt: skip
    occurrence = of_item(agenda(admin_client, member_id=member["id"]), reminder["id"])[0]
    assert occurrence["can_acknowledge"] is True
    acked = admin_client.post(f"/v1/occurrences/{occurrence['id']}/acknowledgements", json={})
    assert acked.status_code == 201 and acked.json()["status"] == "acknowledged"
    assert acked.json()["can_acknowledge"] is False


@pytest.mark.req("REQ-042")
@pytest.mark.spec("SPEC-001")
def test_req042_c3_reminder_occurrence_never_acknowledged(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-042 criterion 3: WHEN a reminder occurrence is never acknowledged THE SYSTEM SHALL mark it `expired` after its repeats end, with no reward penalty."""
    member = create_member(admin_client, "Maya")
    reminder = create_item(
        admin_client, type="reminder", title="Water", start_at=in_hours(1), repeat_every_minutes=30, repeat_max=2,
        assignee_member_ids=[member["id"]],
    )  # fmt: skip
    set_clock(base_url, 1 * HOUR + 30 * 60)  # during the repeats: still waiting
    assert of_item(agenda(admin_client, member_id=member["id"]), reminder["id"])[0]["status"] == "pending"
    set_clock(base_url, 4 * HOUR)  # well after the last repeat
    occurrence = of_item(agenda(admin_client, member_id=member["id"]), reminder["id"])[0]
    assert occurrence["status"] == "expired"
    assert occurrence["item"]["counts_for_rewards"] is False  # reminders never count toward rewards or penalties
