"""Acceptance tests for REQ-021 (SPEC-001): one test per acceptance criterion."""

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    complete,
    create_member,
    local_day,
    member_account,
    new_client,
    past_task,
    sign_in,
)


@pytest.mark.req("REQ-021")
@pytest.mark.spec("SPEC-001")
def test_req021_c1_requests_completion_report_range_interval(admin_client: httpx.Client) -> None:
    """REQ-021 criterion 1: WHEN a user requests a completion report for a range and interval THE SYSTEM SHALL return one bucket per interval per group, including empty buckets."""
    maya = create_member(admin_client, "Maya")
    complete(admin_client, past_task(admin_client, maya["id"], 3))
    past_task(admin_client, maya["id"], 3, "Bins")  # left undone: missed
    query = {"from": local_day(6), "to": local_day(0), "interval": "day", "member_id": maya["id"]}
    body = admin_client.get("/v1/reports/completion", params=query)
    assert body.status_code == 200, body.text
    series = body.json()["series"]
    assert [s["group"]["member_id"] for s in series] == [maya["id"]]
    buckets = series[0]["buckets"]
    assert [b["start"] for b in buckets] == [local_day(d) for d in range(6, -1, -1)]  # empty days included
    day = next(b for b in buckets if b["start"] == local_day(3))
    assert (day["due"], day["done"], day["missed"], day["completion_rate"]) == (2, 1, 1, 0.5)
    assert all(b["due"] == 0 and b["completion_rate"] is None for b in buckets if b["start"] != local_day(3))
    by_item = admin_client.get("/v1/reports/completion", params=query | {"group_by": "item", "interval": "week"}).json()
    assert sorted(s["group"]["label"] for s in by_item["series"]) == ["Bins", "Dishes"]
    assert len({len(s["buckets"]) for s in by_item["series"]}) == 1


@pytest.mark.req("REQ-021")
@pytest.mark.spec("SPEC-001")
def test_req021_c2_member_requests_report(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-021 criterion 2: WHEN a `member` requests a report THE SYSTEM SHALL include only their own and watched members' data."""
    maya, sam, ana = (create_member(admin_client, n) for n in ("Maya", "Sam", "Ana"))
    for member in (maya, sam, ana):
        past_task(admin_client, member["id"], 2)
    kid = member_account(base_url, admin_account, maya["id"])
    assert admin_client.patch(f"/v1/members/{sam['id']}", json={"watcher_user_ids": [kid.user_id]}).status_code == 200
    query = {"from": local_day(3), "to": local_day(0), "interval": "week"}
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        series = c.get("/v1/reports/completion", params=query).json()["series"]
        assert {s["group"]["member_id"] for s in series} == {maya["id"], sam["id"]}
        assert c.get("/v1/reports/completion", params=query | {"member_id": ana["id"]}).status_code == 404
        csv_text = c.get("/v1/reports/exports", params=query | {"report": "completion"}).text
        assert ana["id"] not in csv_text and maya["id"] in csv_text
