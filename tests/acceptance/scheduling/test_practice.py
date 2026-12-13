"""Acceptance tests for REQ-017 (SPEC-001): one test per acceptance criterion. Practice reports (REQ-022) are
checked in tests/acceptance/reports/test_practice_report.py, including unscheduled sessions."""

from datetime import UTC, datetime, timedelta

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
    stamp,
)


@pytest.mark.req("REQ-017")
@pytest.mark.spec("SPEC-001")
def test_req017_c1_practice_task_occurrence_completed_practice_minutes(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-017 criterion 1: WHEN a practice task occurrence is completed with `practice_minutes` THE SYSTEM SHALL store the minutes against the member and instrument."""
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    task = create_item(
        admin_client, type="task", title="Violin practice", start_at=in_hours(-0.5), instrument="violin",
        target_minutes=30, assignee_member_ids=[member["id"]],
    )  # fmt: skip
    occurrence = of_item(agenda(admin_client, member_id=member["id"]), task["id"])[0]
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        done = c.post(
            f"/v1/occurrences/{occurrence['id']}/completions", json={"practice_minutes": 35, "note": "Minuet"}
        )
        assert done.status_code == 201, done.text
        assert done.json()["practice_minutes"] == 35
        sessions = c.get("/v1/practice-sessions", params={"member_id": member["id"]}).json()["data"]
    assert len(sessions) == 1
    session = sessions[0]
    assert session["member"]["id"] == member["id"] and session["instrument"] == "violin"
    assert session["duration_minutes"] == 35 and session["occurrence_id"] == occurrence["id"]


@pytest.mark.req("REQ-017")
@pytest.mark.spec("SPEC-001")
def test_req017_c2_logs_unscheduled_practice_session(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-017 criterion 2: WHEN a user logs an unscheduled practice session THE SYSTEM SHALL store it and include it in practice reports."""
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    started = datetime.now(UTC) - timedelta(hours=1)
    body = {"member_id": member["id"], "instrument": "piano", "started_at": stamp(started), "duration_minutes": 20,
            "notes": "Extra practice before the recital"}  # fmt: skip
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        created = c.post("/v1/practice-sessions", json=body)
        assert created.status_code == 201, created.text
        assert created.headers["Location"] == f"/v1/practice-sessions/{created.json()['id']}"
        for field in ("instrument", "started_at", "duration_minutes", "notes"):
            assert created.json()[field] == body[field]
        assert created.json()["occurrence_id"] is None
        listed = c.get("/v1/practice-sessions", params={"from": stamp(started - timedelta(minutes=1))}).json()["data"]
        assert [s["id"] for s in listed] == [created.json()["id"]]
        sam = create_member(admin_client, "Sam")
        assert c.post("/v1/practice-sessions", json=body | {"member_id": sam["id"]}).status_code == 422
