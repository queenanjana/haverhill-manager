"""Fixtures for scheduling unit tests: a signed-in guardian and family members."""

from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from django.test import Client
from members.models import Member

from accounts.models import User
from core.clock import now
from core.timefmt import utc_stamp
from tests.unit.conftest import sign_in

JSON = "application/json"


def later(hours: float = 2) -> str:
    return utc_stamp(now() + timedelta(hours=hours))


@pytest.fixture
def family(make_user: Callable[..., User]) -> dict[str, Any]:
    maya = Member.objects.create(display_name="Maya", colour="#7C3AED")
    sam = Member.objects.create(display_name="Sam", colour="#0EA5E9")
    parent = make_user(email="parent@example.com", role="guardian")
    kid = make_user(email="maya@example.com", role="member")
    kid.member = maya
    kid.save()
    return {"maya": maya, "sam": sam, "parent": parent, "kid": kid}


@pytest.fixture
def parent_client(client: Client, family: dict[str, Any]) -> Client:
    sign_in(client, "parent@example.com")
    return client


@pytest.fixture
def kid_client(family: dict[str, Any]) -> Client:
    kid = Client()
    sign_in(kid, "maya@example.com")
    return kid


def create_item(c: Client, **fields: Any) -> dict[str, Any]:
    response = c.post("/v1/items", fields, content_type=JSON)
    assert response.status_code == 201, response.content
    body: dict[str, Any] = response.json()
    return body


def agenda(c: Client, **filters: str) -> list[dict[str, Any]]:
    params = {"from": utc_stamp(now() - timedelta(days=2)), "to": utc_stamp(now() + timedelta(days=3))} | filters
    response = c.get("/v1/occurrences", params)
    assert response.status_code == 200, response.content
    data: list[dict[str, Any]] = response.json()["data"]
    return data
