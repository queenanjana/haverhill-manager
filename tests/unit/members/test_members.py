"""Unit tests for member profiles and their visibility (REQ-011, REQ-007)."""

from collections.abc import Callable

import pytest
from django.test import Client
from members.models import Member

from accounts.models import User
from tests.unit.conftest import sign_in

JSON = "application/json"


@pytest.mark.req("REQ-011")
def test_guardian_creates_and_archives_member_with_history(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    sign_in(client)
    created = client.post("/v1/members", {"display_name": "Maya", "colour": "#7c3aed"}, content_type=JSON)
    assert created.status_code == 201 and created["Location"].endswith(created.json()["id"])
    member_id = created.json()["id"]
    assert created.json()["colour"] == "#7C3AED" and created.json()["archived_at"] is None
    item = client.post(
        "/v1/items",
        {
            "type": "reminder",
            "title": "Water",
            "start_at": "2030-01-01T15:00:00.000Z",
            "assignee_member_ids": [member_id],
        },
        content_type=JSON,
    )
    assert item.status_code == 201, item.content
    assert client.delete(f"/v1/members/{member_id}").status_code == 204
    assert Member.objects.get(pk=member_id).archived_at is not None
    assert client.get("/v1/members").json()["data"] == []
    assert len(client.get("/v1/members?archived=true").json()["data"]) == 1


@pytest.mark.req("REQ-011")
def test_member_without_history_is_removed(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    sign_in(client)
    member_id = client.post("/v1/members", {"display_name": "Sam", "colour": "#000000"}, content_type=JSON).json()["id"]
    assert client.delete(f"/v1/members/{member_id}").status_code == 204
    assert not Member.objects.filter(pk=member_id).exists()


@pytest.mark.req("REQ-007")
def test_member_role_sees_own_and_watched_only(client: Client, make_user: Callable[..., User]) -> None:
    own, other = (
        Member.objects.create(display_name="Kid", colour="#111111"),
        Member.objects.create(display_name="Sibling", colour="#222222"),
    )
    kid = make_user(email="kid@example.com", role="member")
    kid.member = own
    kid.save()
    sign_in(client, "kid@example.com")
    assert [m["id"] for m in client.get("/v1/members").json()["data"]] == [own.pk]
    assert client.get(f"/v1/members/{other.pk}").status_code == 404
    assert client.patch(f"/v1/members/{own.pk}", {"display_name": "X"}, content_type=JSON).status_code == 403
    assert client.post("/v1/members", {"display_name": "Y", "colour": "#333333"}, content_type=JSON).status_code == 403
    assert client.get("/v1/me").json()["member_id"] == own.pk
