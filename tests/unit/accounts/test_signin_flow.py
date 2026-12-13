"""Unit tests for sign-in, codes, sessions and throttling (REQ-004, REQ-005, REQ-009)."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from django.core import mail
from django.test import Client

from accounts.models import User
from core.clock import OFFSET_KEY
from core.models import Setting
from tests.unit.conftest import PASSWORD, last_code, sign_in

JSON = "application/json"


def shift_clock(delta: timedelta) -> None:
    Setting.objects.update_or_create(key=OFFSET_KEY, defaults={"value": delta.total_seconds()})


@pytest.mark.req("REQ-004")
def test_password_step_sends_code_and_starts_no_session(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    response = client.post(
        "/v1/auth/sessions", {"identifier": "ADMIN@example.com", "password": PASSWORD}, content_type=JSON
    )
    assert response.status_code == 202
    assert set(response.json()) == {"challenge_id", "channel", "destination_hint", "expires_at", "resend_available_at"}
    assert len(mail.outbox) == 1 and len(last_code()) == 6
    assert client.get("/v1/me").status_code == 401


@pytest.mark.req("REQ-004")
def test_correct_code_signs_in(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    body = sign_in(client)
    assert body["user"]["role"] == "admin"  # type: ignore[index]  # JSON body
    assert body["session_expires_at"]
    assert client.get("/v1/me").json()["email"] == "admin@example.com"


@pytest.mark.req("REQ-004")
def test_wrong_password_and_unknown_user_get_same_problem(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    wrong = client.post(
        "/v1/auth/sessions", {"identifier": "admin@example.com", "password": "nope-nope-nope"}, content_type=JSON
    )
    unknown = client.post(
        "/v1/auth/sessions", {"identifier": "who@example.com", "password": "nope-nope-nope"}, content_type=JSON
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong["Content-Type"] == "application/problem+json"
    strip = ("instance", "request_id")
    assert {k: v for k, v in wrong.json().items() if k not in strip} == {
        k: v for k, v in unknown.json().items() if k not in strip
    }


@pytest.mark.req("REQ-004")
def test_five_wrong_codes_invalidate_challenge(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    challenge = client.post(
        "/v1/auth/sessions", {"identifier": "admin@example.com", "password": PASSWORD}, content_type=JSON
    ).json()["challenge_id"]
    code = last_code()
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        response = client.post(
            "/v1/auth/mfa-verifications", {"challenge_id": challenge, "code": wrong}, content_type=JSON
        )
        assert response.status_code == 401
    final = client.post("/v1/auth/mfa-verifications", {"challenge_id": challenge, "code": code}, content_type=JSON)
    assert final.status_code == 410


@pytest.mark.req("REQ-004")
def test_expired_code_refused(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    challenge = client.post(
        "/v1/auth/sessions", {"identifier": "admin@example.com", "password": PASSWORD}, content_type=JSON
    ).json()["challenge_id"]
    shift_clock(timedelta(minutes=11))
    response = client.post(
        "/v1/auth/mfa-verifications", {"challenge_id": challenge, "code": last_code()}, content_type=JSON
    )
    assert response.status_code == 410


@pytest.mark.req("REQ-004")
def test_trusted_device_skips_code_until_30_days(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    sign_in(client, trust=True)
    client.delete("/v1/auth/sessions/current")
    again = client.post(
        "/v1/auth/sessions", {"identifier": "admin@example.com", "password": PASSWORD}, content_type=JSON
    )
    assert again.status_code == 200
    client.delete("/v1/auth/sessions/current")
    shift_clock(timedelta(days=30, minutes=1))
    later = client.post(
        "/v1/auth/sessions", {"identifier": "admin@example.com", "password": PASSWORD}, content_type=JSON
    )
    assert later.status_code == 202


@pytest.mark.req("REQ-004")
def test_trusted_device_days_is_capped_at_30(make_user: Callable[..., User]) -> None:
    from core.settings_service import set_setting, trusted_device_days

    set_setting("trusted_device_days", 90)
    assert trusted_device_days() == 30
    set_setting("trusted_device_days", 0)
    assert trusted_device_days() == 0


@pytest.mark.req("REQ-005")
def test_idle_and_absolute_session_limits(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    sign_in(client)
    shift_clock(timedelta(days=13))
    assert client.get("/v1/me").status_code == 200
    shift_clock(timedelta(days=26))  # 13 idle days since the last request
    assert client.get("/v1/me").status_code == 200
    shift_clock(timedelta(days=30, seconds=1))
    assert client.get("/v1/me").status_code == 401


@pytest.mark.req("REQ-005")
def test_idle_session_ends(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    sign_in(client)
    shift_clock(timedelta(days=14, seconds=1))
    assert client.get("/v1/me").status_code == 401


@pytest.mark.req("REQ-005")
def test_sign_out(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    sign_in(client)
    assert client.delete("/v1/auth/sessions/current").status_code == 204
    response = client.get("/v1/auth/sessions/current")
    assert response.status_code == 401 and response["Content-Type"] == "application/problem+json"


@pytest.mark.req("REQ-009")
def test_failed_sign_ins_throttled(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    for _ in range(10):
        assert (
            client.post(
                "/v1/auth/sessions", {"identifier": "admin@example.com", "password": "wrong-wrong-1"}, content_type=JSON
            ).status_code
            == 401
        )
    blocked = client.post(
        "/v1/auth/sessions", {"identifier": "admin@example.com", "password": PASSWORD}, content_type=JSON
    )
    assert blocked.status_code == 429 and int(blocked["Retry-After"]) > 0
    shift_clock(timedelta(minutes=16))
    assert (
        client.post(
            "/v1/auth/sessions", {"identifier": "admin@example.com", "password": PASSWORD}, content_type=JSON
        ).status_code
        == 202
    )


@pytest.mark.req("REQ-009")
def test_more_than_five_codes_an_hour_throttled(client: Client, make_user: Callable[..., User]) -> None:
    make_user()
    for _ in range(5):
        assert (
            client.post(
                "/v1/auth/sessions", {"identifier": "admin@example.com", "password": PASSWORD}, content_type=JSON
            ).status_code
            == 202
        )
    assert (
        client.post(
            "/v1/auth/sessions", {"identifier": "admin@example.com", "password": PASSWORD}, content_type=JSON
        ).status_code
        == 429
    )


@pytest.mark.req("REQ-004")
def test_disabled_user_cannot_sign_in(client: Client, make_user: Callable[..., User]) -> None:
    make_user(status="disabled")
    assert (
        client.post(
            "/v1/auth/sessions", {"identifier": "admin@example.com", "password": PASSWORD}, content_type=JSON
        ).status_code
        == 401
    )


@pytest.mark.req("REQ-004")
def test_unknown_fields_rejected(client: Client, make_user: Callable[..., User]) -> None:
    response = client.post(
        "/v1/auth/sessions", {"identifier": "a@b.c", "password": "x", "role": "admin"}, content_type=JSON
    )
    assert response.status_code == 422
    assert response.json()["errors"] == [{"field": "role", "message": "Unknown field."}]
