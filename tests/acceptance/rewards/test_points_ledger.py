"""Acceptance tests for REQ-039 (SPEC-001): one test per acceptance criterion, through the API."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest

from tests.acceptance.conftest import (
    HOUSEHOLD_ZONE,
    Account,
    create_account,
    create_member,
    emails_to,
    latest_email_text,
    member_account,
    new_client,
    sign_in,
)


def add(c: httpx.Client, member_id: str, kind: str, points: int, note: str) -> httpx.Response:
    return c.post(
        "/v1/points/ledger-entries", json={"member_id": member_id, "kind": kind, "points": points, "note": note}
    )


def balances(c: httpx.Client) -> dict[str, dict[str, object]]:
    response = c.get("/v1/points/balances")
    assert response.status_code == 200, response.text
    return {row["member_id"]: row for row in response.json()["data"]}


@pytest.mark.req("REQ-039")
@pytest.mark.spec("SPEC-001")
def test_req039_c1_requests_balances(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-039 criterion 1: WHEN a user requests balances THE SYSTEM SHALL return each visible member's current balance and this week's earned and lost points."""
    maya = create_member(admin_client, "Maya")["id"]
    sam = create_member(admin_client, "Sam")["id"]
    assert add(admin_client, maya, "adjustment", 12, "Helped with groceries").status_code == 201
    assert add(admin_client, maya, "adjustment", -2, "Left the bikes out").status_code == 201
    today = datetime.now(ZoneInfo(HOUSEHOLD_ZONE)).date()
    row = balances(admin_client)[maya]
    assert row == {"member_id": maya, "display_name": row["display_name"], "balance": 10,
                   "week_start": (today - timedelta(days=today.weekday())).isoformat(), "earned_this_week": 12,
                   "lost_this_week": -2}  # fmt: skip
    assert balances(admin_client)[sam]["balance"] == 0
    kid = member_account(base_url, admin_account, maya)
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        assert list(balances(c)) == [maya]  # only the members this user can see


@pytest.mark.req("REQ-039")
@pytest.mark.spec("SPEC-001")
def test_req039_c2_guardian_adds_adjustment_redemption_note(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-039 criterion 2: WHEN a guardian adds an adjustment or redemption with a note THE SYSTEM SHALL record it in the ledger and update the balance."""
    maya = create_member(admin_client, "Maya")["id"]
    guardian = create_account(base_url, admin_account, "guardian", "guardian")
    with new_client(base_url) as c:
        assert sign_in(c, guardian).status_code == 200
        assert add(c, maya, "adjustment", 30, "Great week of practice").status_code == 201
        redeemed = add(c, maya, "redemption", -25, "Movie night pick")
        assert redeemed.status_code == 201, redeemed.text
        entry = redeemed.json()
        assert (entry["kind"], entry["points"], entry["note"], entry["created_by"]) == (
            "redemption", -25, "Movie night pick", guardian.user_id
        )  # fmt: skip
        history = c.get("/v1/points/ledger-entries", params={"member_id": maya}).json()["data"]
        assert [(e["kind"], e["points"]) for e in history] == [("redemption", -25), ("adjustment", 30)]
        assert balances(c)[maya]["balance"] == 5
        assert add(c, maya, "daily_reward", 10, "Not allowed").status_code == 422  # automatic kinds are refused


@pytest.mark.req("REQ-039")
@pytest.mark.spec("SPEC-001")
def test_req039_c3_member_tries_add_ledger_entry(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-039 criterion 3: WHEN a member tries to add a ledger entry THE SYSTEM SHALL respond 403."""
    maya = create_member(admin_client, "Maya")["id"]
    kid = member_account(base_url, admin_account, maya)
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        response = add(c, maya, "adjustment", 100, "Bonus for me")
        assert response.status_code == 403
        assert response.headers["Content-Type"] == "application/problem+json"
    assert balances(admin_client)[maya]["balance"] == 0


@pytest.mark.req("REQ-039")
@pytest.mark.spec("SPEC-001")
def test_req039_c4_member_earns_loses_points(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-039 criterion 4: WHEN a member earns or loses points THE SYSTEM SHALL notify them with the reason."""
    maya = create_member(admin_client, "Maya")["id"]
    kid = member_account(base_url, admin_account, maya)
    before = len(emails_to(kid.email))
    assert add(admin_client, maya, "adjustment", 5, "Helped with groceries").status_code == 201
    assert "earned 5 points: Helped with groceries" in latest_email_text(kid.email, before, wait=120)
    before = len(emails_to(kid.email))
    assert add(admin_client, maya, "adjustment", -3, "Left the bikes out").status_code == 201
    assert "lost 3 points: Left the bikes out" in latest_email_text(kid.email, before, wait=120)
