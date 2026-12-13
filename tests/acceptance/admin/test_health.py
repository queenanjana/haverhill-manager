"""Acceptance tests for REQ-029 (SPEC-001): one test per acceptance criterion."""

import random

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    agenda,
    create_item,
    create_member,
    in_hours,
    link_telegram,
    member_account,
    new_client,
    of_item,
    save_channels,
    sign_in,
    wait_for,
)


@pytest.mark.req("REQ-029")
@pytest.mark.spec("SPEC-001")
def test_req029_c1_administrator_lists_notifications_status_failed(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-029 criterion 1: WHEN an administrator lists notifications with `status=failed` THE SYSTEM SHALL return failed deliveries with the provider error."""
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        link_telegram(c, -random.randint(10**8, 10**9))  # noqa: S311  # the double fails chats below 0
        save_channels(c, ["telegram"])
    item = create_item(admin_client, type="reminder", title="Bins out", start_at=in_hours(70 / 3600),
                       assignee_member_ids=[member["id"]])  # fmt: skip
    occurrence_id = of_item(agenda(admin_client, member_id=member["id"]), item["id"])[0]["id"]

    def failed() -> list[dict[str, object]]:
        response = admin_client.get("/v1/admin/notifications", params={"status": "failed"})
        assert response.status_code == 200, response.text
        return [r for r in response.json()["data"] if r["occurrence_id"] == occurrence_id]

    row = wait_for(failed, timeout=240)[0]
    assert row["status"] == "failed" and row["channel"] == "telegram" and row["user_id"] == kid.user_id
    assert "Bad Gateway" in str(row["error"])
    everything = admin_client.get("/v1/admin/notifications", params={"status": "failed", "page_size": "200"})
    assert {r["status"] for r in everything.json()["data"]} == {"failed"}


@pytest.mark.req("REQ-029")
@pytest.mark.spec("SPEC-001")
def test_req029_c2_get_v1_health_called(client: httpx.Client) -> None:
    """REQ-029 criterion 2: WHEN `GET /v1/health` is called THE SYSTEM SHALL respond 200 with database and worker status and no personal data."""
    response = client.get("/v1/health")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "ok" and body["database"] == "ok" and body["worker"] == "ok"
    assert set(body) == {"status", "database", "worker", "version", "checked_at"}
    assert "@" not in response.text and "+1" not in response.text
