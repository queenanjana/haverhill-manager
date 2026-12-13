"""Acceptance tests for REQ-022 (SPEC-001): one test per acceptance criterion. Also covers the report half of
REQ-017 criterion 2: unscheduled sessions are included."""

import httpx
import pytest

from tests.acceptance.conftest import complete, create_member, local_day, local_noon, past_task


@pytest.mark.req("REQ-022")
@pytest.mark.req("REQ-017")
@pytest.mark.spec("SPEC-001")
def test_req022_c1_practice_report_requested(admin_client: httpx.Client) -> None:
    """REQ-022 criterion 1: WHEN a practice report is requested THE SYSTEM SHALL return total minutes, target minutes and session count per interval."""
    maya = create_member(admin_client, "Maya")
    violin = past_task(admin_client, maya["id"], 2, "Violin", instrument="violin", target_minutes=30)
    complete(admin_client, violin, practice_minutes=25)
    past_task(admin_client, maya["id"], 1, "Violin", instrument="violin", target_minutes=30)  # not practised
    logged = {"member_id": maya["id"], "instrument": "violin", "started_at": local_noon(1), "duration_minutes": 15}
    assert admin_client.post("/v1/practice-sessions", json=logged).status_code == 201
    query = {"from": local_day(2), "to": local_day(1), "interval": "day", "member_id": maya["id"]}
    body = admin_client.get("/v1/reports/practice", params=query)
    assert body.status_code == 200, body.text
    assert body.json()["series"][0]["buckets"] == [
        {"start": local_day(2), "minutes": 25, "target_minutes": 30, "sessions": 1},
        {"start": local_day(1), "minutes": 15, "target_minutes": 30, "sessions": 1},
    ]
    piano = admin_client.get("/v1/reports/practice", params=query | {"instrument": "piano"}).json()
    assert all(b["minutes"] == 0 and b["sessions"] == 0 for b in piano["series"][0]["buckets"])
