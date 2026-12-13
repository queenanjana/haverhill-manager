"""Acceptance tests for REQ-020 (SPEC-001): one test per acceptance criterion. The push service is a staging
double that accepts pushes, or answers 410 for endpoints named gone-*."""

import base64
import os
import time
import uuid

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from tests.acceptance.conftest import (
    Account,
    create_item,
    create_member,
    in_hours,
    member_account,
    new_client,
    pushes_to,
    save_channels,
    setting,
    sign_in,
    wait_for,
)


def browser_keys() -> dict[str, str]:
    """Keys like a browser's PushSubscription.toJSON(): a P-256 public key and a 16-byte auth secret."""
    point = ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )  # fmt: skip
    return {"p256dh": b64(point), "auth": b64(os.urandom(16))}


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def subscribed_kid(
    base_url: str, admin_client: httpx.Client, admin_account: Account, name: str
) -> tuple[str, Account, str]:
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        body = {"endpoint": f"{setting('PUSH_DOUBLE_URL')}/{name}", "keys": browser_keys(), "expirationTime": None}
        created = c.post("/v1/me/push-subscriptions", json=body)
        assert created.status_code == 201, created.text
        save_channels(c, ["push"])
    return member["id"], kid, str(created.json()["id"])


@pytest.mark.req("REQ-020")
@pytest.mark.spec("SPEC-001")
def test_req020_c1_client_registers_push_subscription(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-020 criterion 1: WHEN a client registers a push subscription THE SYSTEM SHALL store it for the signed-in user and use it for push reminders."""
    name = f"ok-{uuid.uuid4().hex[:10]}"
    member_id, kid, subscription_id = subscribed_kid(base_url, admin_client, admin_account, name)
    create_item(
        admin_client, type="reminder", title="Push me", start_at=in_hours(40 / 3600), assignee_member_ids=[member_id]
    )
    push = wait_for(lambda: pushes_to(name))[0]
    assert push["encoding"] == "aes128gcm" and push["has_vapid"] and int(push["bytes"]) > 0
    time.sleep(3)
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        assert c.delete(f"/v1/me/push-subscriptions/{subscription_id}").status_code == 204  # still stored


@pytest.mark.req("REQ-020")
@pytest.mark.spec("SPEC-001")
def test_req020_c2_push_service_reports_subscription_gone(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-020 criterion 2: WHEN the push service reports a subscription gone (404 or 410) THE SYSTEM SHALL delete it."""
    name = f"gone-{uuid.uuid4().hex[:10]}"
    member_id, kid, subscription_id = subscribed_kid(base_url, admin_client, admin_account, name)
    create_item(
        admin_client, type="reminder", title="Push me", start_at=in_hours(40 / 3600), assignee_member_ids=[member_id]
    )
    wait_for(lambda: pushes_to(name))
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        time.sleep(3)  # the app deletes it as soon as the push service answers
        assert c.delete(f"/v1/me/push-subscriptions/{subscription_id}").status_code == 404
