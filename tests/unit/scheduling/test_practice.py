"""Unit tests for music practice sessions (REQ-017)."""

from datetime import timedelta
from typing import Any

import pytest
from django.test import Client
from scheduling.models import Occurrence, PracticeSession

from core.clock import now
from core.timefmt import utc_stamp
from tests.unit.scheduling.conftest import JSON, create_item, later


def practice_task(c: Client, member_id: str) -> dict[str, Any]:
    return create_item(
        c, type="task", title="Violin", start_at=later(-0.5), instrument="violin", target_minutes=30,
        assignee_member_ids=[member_id],
    )  # fmt: skip


@pytest.mark.req("REQ-017")
def test_completion_records_minutes_and_undo_removes_them(kid_client: Client, family: dict[str, Any]) -> None:
    task = practice_task(kid_client, family["maya"].pk)
    occurrence = Occurrence.objects.get(item_id=task["id"])
    done = kid_client.post(f"/v1/occurrences/{occurrence.pk}/completions", {"practice_minutes": 35}, content_type=JSON)
    assert done.status_code == 201 and done.json()["practice_minutes"] == 35
    session = PracticeSession.objects.get()
    assert (session.member, session.instrument, session.duration_minutes) == (family["maya"], "violin", 35)
    listed = kid_client.get("/v1/practice-sessions").json()["data"]
    assert listed[0]["occurrence_id"] == occurrence.pk and listed[0]["started_at"].endswith("Z")
    assert kid_client.delete(f"/v1/occurrences/{occurrence.pk}/completions/current").status_code == 204
    assert PracticeSession.objects.count() == 0


@pytest.mark.req("REQ-017")
def test_no_minutes_or_no_instrument_records_nothing(parent_client: Client, family: dict[str, Any]) -> None:
    task = practice_task(parent_client, family["maya"].pk)
    chore = create_item(
        parent_client, type="task", title="Dishes", start_at=later(-0.5), assignee_member_ids=[family["maya"].pk]
    )
    for item in (task, chore):
        row = Occurrence.objects.get(item_id=item["id"])
        body = {} if item is task else {"practice_minutes": 10}
        assert parent_client.post(f"/v1/occurrences/{row.pk}/completions", body, content_type=JSON).status_code == 201
    assert PracticeSession.objects.count() == 0


@pytest.mark.req("REQ-017")
def test_log_unscheduled_session(kid_client: Client, parent_client: Client, family: dict[str, Any]) -> None:
    body = {"member_id": family["maya"].pk, "instrument": "piano", "started_at": utc_stamp(now() - timedelta(hours=1)),
            "duration_minutes": 20, "notes": "Scales"}  # fmt: skip
    created = kid_client.post("/v1/practice-sessions", body, content_type=JSON)
    assert created.status_code == 201, created.content
    assert created.json()["occurrence_id"] is None and created.json()["member"]["id"] == family["maya"].pk
    assert created["Location"] == f"/v1/practice-sessions/{created.json()['id']}"
    other = kid_client.post("/v1/practice-sessions", body | {"member_id": family["sam"].pk}, content_type=JSON)
    assert other.status_code == 422  # Maya cannot see Sam
    assert (
        parent_client.post(
            "/v1/practice-sessions", body | {"member_id": family["sam"].pk}, content_type=JSON
        ).status_code
        == 201
    )
    future = kid_client.post("/v1/practice-sessions", body | {"started_at": later(1)}, content_type=JSON)
    assert future.status_code == 422
    naive = kid_client.post("/v1/practice-sessions", body | {"started_at": "2026-12-12T10:00:00"}, content_type=JSON)
    assert naive.status_code == 422
    assert [s["instrument"] for s in kid_client.get("/v1/practice-sessions").json()["data"]] == ["piano"]
    by_parent = parent_client.get("/v1/practice-sessions", {"member_id": family["sam"].pk}).json()["data"]
    assert len(by_parent) == 1
    ranged = parent_client.get("/v1/practice-sessions", {"from": later(-0.1)}).json()["data"]
    assert ranged == []
