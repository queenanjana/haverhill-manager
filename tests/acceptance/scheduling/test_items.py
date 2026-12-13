"""Acceptance tests for REQ-012 (SPEC-001): one test per acceptance criterion."""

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


@pytest.mark.req("REQ-012")
@pytest.mark.spec("SPEC-001")
def test_req012_c1_creates_item(admin_client: httpx.Client) -> None:
    """REQ-012 criterion 1: WHEN a user creates an item THE SYSTEM SHALL require `type` to be `task`, `event` or `reminder`, plus a title, a start and at least one assigned member, and SHALL respond 201 with a `Location` header."""
    member = create_member(admin_client, "Maya")
    base = {"type": "task", "title": "Dishes", "start_at": in_hours(2), "assignee_member_ids": [member["id"]]}
    for missing in ("type", "title", "start_at", "assignee_member_ids"):
        body = {k: v for k, v in base.items() if k != missing}
        assert admin_client.post("/v1/items", json=body).status_code == 422, missing
    assert admin_client.post("/v1/items", json=base | {"type": "chore"}).status_code == 422
    assert admin_client.post("/v1/items", json=base | {"assignee_member_ids": []}).status_code == 422
    for kind in ("task", "event", "reminder"):
        response = admin_client.post("/v1/items", json=base | {"type": kind})
        assert response.status_code == 201
        assert response.headers["location"] == f"/v1/items/{response.json()['id']}"


@pytest.mark.req("REQ-012")
@pytest.mark.spec("SPEC-001")
def test_req012_c2_member_creates_item_kind_assigned_only(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-012 criterion 2: WHEN a `member` creates an item of any kind assigned only to their own profile THE SYSTEM SHALL accept it with every option (recurrence, reminders, notes, duration), and SHALL respond 403 for an item assigned to anyone else."""
    own, sibling = create_member(admin_client, "Maya"), create_member(admin_client, "Sam")
    kid = member_account(base_url, admin_account, own["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        for kind in ("task", "event", "reminder"):
            item = create_item(
                c, type=kind, title=f"My {kind}", start_at=in_hours(3), duration_minutes=30, notes="all mine",
                rrule="FREQ=WEEKLY;BYDAY=MO", assignee_member_ids=[own["id"]],
                **({"reminders": [{"offset_minutes": 10}]} if kind != "reminder" else {"repeat_every_minutes": 10}),
            )  # fmt: skip
            assert item["notes"] == "all mine" and item["rrule"] == "FREQ=WEEKLY;BYDAY=MO"
        other = c.post(
            "/v1/items",
            json={"type": "task", "title": "Not mine", "start_at": in_hours(3), "assignee_member_ids": [sibling["id"]]},
        )
        assert other.status_code == 403


@pytest.mark.req("REQ-012")
@pytest.mark.spec("SPEC-001")
def test_req012_c3_member_edits_deletes_item(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-012 criterion 3: WHEN a `member` edits or deletes an item THE SYSTEM SHALL allow it only for items they created; guardians and admins may edit or delete any item, including those kids created, and may add more items for any member."""
    own = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, own["id"])
    parents_item = create_item(
        admin_client, type="task", title="Tidy room", start_at=in_hours(2), assignee_member_ids=[own["id"]]
    )
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        kids_item = create_item(
            c, type="reminder", title="Call Ana", start_at=in_hours(2), assignee_member_ids=[own["id"]]
        )
        patch = c.patch(f"/v1/items/{kids_item['id']}", json={"title": "Call Ana back"}, headers={"If-Match": '"1"'})
        assert patch.status_code == 200
        assert (
            c.patch(f"/v1/items/{parents_item['id']}", json={"title": "No"}, headers={"If-Match": '"1"'}).status_code
            == 403
        )
        assert c.delete(f"/v1/items/{parents_item['id']}").status_code == 403
    edited = admin_client.patch(
        f"/v1/items/{kids_item['id']}", json={"title": "Call Ana tonight"}, headers={"If-Match": '"2"'}
    )
    assert edited.status_code == 200
    assert admin_client.delete(f"/v1/items/{kids_item['id']}").status_code == 204
    create_item(admin_client, type="event", title="Dentist", start_at=in_hours(30), assignee_member_ids=[own["id"]])


@pytest.mark.req("REQ-012")
@pytest.mark.spec("SPEC-001")
def test_req012_c4_item_updated_stale_if_match_etag(admin_client: httpx.Client) -> None:
    """REQ-012 criterion 4: WHEN an item is updated with a stale `If-Match` ETag THE SYSTEM SHALL respond 412."""
    member = create_member(admin_client, "Maya")
    item = admin_client.post(
        "/v1/items",
        json={"type": "reminder", "title": "Water", "start_at": in_hours(2), "assignee_member_ids": [member["id"]]},
    )
    etag = item.headers["etag"]
    first = admin_client.patch(f"/v1/items/{item.json()['id']}", json={"title": "Water!"}, headers={"If-Match": etag})
    assert first.status_code == 200 and first.headers["etag"] != etag
    stale = admin_client.patch(f"/v1/items/{item.json()['id']}", json={"title": "Juice"}, headers={"If-Match": etag})
    assert stale.status_code == 412
    assert stale.headers["content-type"].startswith("application/problem+json")


@pytest.mark.req("REQ-012")
@pytest.mark.spec("SPEC-001")
def test_req012_c5_item_deleted(admin_client: httpx.Client) -> None:
    """REQ-012 criterion 5: WHEN an item is deleted THE SYSTEM SHALL archive it and its linked items, remove their future occurrences and keep past ones."""
    member = create_member(admin_client, "Maya")
    past = create_item(
        admin_client, type="task", title="Yesterday's chore", start_at=in_hours(-20), assignee_member_ids=[member["id"]]
    )
    future = create_item(
        admin_client, type="task", title="Tomorrow's chore", start_at=in_hours(20), assignee_member_ids=[member["id"]]
    )
    for item in (past, future):
        assert admin_client.delete(f"/v1/items/{item['id']}").status_code == 204
        assert admin_client.get(f"/v1/items/{item['id']}").json()["archived_at"] is not None
        linked = admin_client.get(f"/v1/items/{item['linked_event_id']}").json()
        assert linked["archived_at"] is not None
    rows = agenda(admin_client, member_id=member["id"])
    assert of_item(rows, future["id"]) == [] and of_item(rows, future["linked_event_id"]) == []
    assert len(of_item(rows, past["id"])) == 1
