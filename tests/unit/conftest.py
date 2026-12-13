"""Unit-test fixtures (white box; REQ-001, REQ-004, REQ-005, REQ-008, REQ-009 support)."""

import re
from collections.abc import Callable

import pytest
from django.core import mail
from django.test import Client

from accounts.models import User

PASSWORD = "a long passphrase for tests"  # noqa: S105  # test value


@pytest.fixture
def make_user(db: None) -> Callable[..., User]:
    def make(email: str = "admin@example.com", role: str = "admin", status: str = "active") -> User:
        user = User(email=email, display_name="Test", role=role, status=status)
        user.set_password(PASSWORD)
        user.save()
        return user

    return make


def last_code() -> str:
    match = re.search(r"\b(\d{6})\b", str(mail.outbox[-1].body))
    assert match is not None
    return match.group(1)


def sign_in(client: Client, email: str = "admin@example.com", trust: bool = False) -> dict[str, object]:
    started = client.post(
        "/v1/auth/sessions", {"identifier": email, "password": PASSWORD}, content_type="application/json"
    )
    assert started.status_code == 202, started.content
    challenge = started.json()["challenge_id"]
    done = client.post(
        "/v1/auth/mfa-verifications",
        {"challenge_id": challenge, "code": last_code(), "trust_device": trust},
        content_type="application/json",
    )
    assert done.status_code == 200, done.content
    body: dict[str, object] = done.json()
    return body
