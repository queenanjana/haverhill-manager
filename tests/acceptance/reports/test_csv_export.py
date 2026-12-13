"""Acceptance tests for REQ-024 (SPEC-001): one test per acceptance criterion."""

import csv
import io

import httpx
import pytest

from tests.acceptance.conftest import complete, create_member, local_day, past_task


@pytest.mark.req("REQ-024")
@pytest.mark.spec("SPEC-001")
def test_req024_c1_report_requested_format_csv(admin_client: httpx.Client) -> None:
    """REQ-024 criterion 1: WHEN a report is requested with `format=csv` THE SYSTEM SHALL return `text/csv` with a header row and the same data as the JSON report."""
    maya = create_member(admin_client, "Maya")
    complete(admin_client, past_task(admin_client, maya["id"], 1))
    query = {"from": local_day(2), "to": local_day(0), "interval": "day", "member_id": maya["id"]}
    data = admin_client.get("/v1/reports/completion", params=query).json()
    as_csv = admin_client.get("/v1/reports/completion", params=query | {"format": "csv"})
    assert as_csv.status_code == 200 and as_csv.headers["content-type"].startswith("text/csv")
    assert as_csv.headers["content-disposition"].startswith('attachment; filename="completion_')
    rows = list(csv.DictReader(io.StringIO(as_csv.text)))
    buckets = data["series"][0]["buckets"]
    assert len(rows) == len(buckets)
    for row, bucket in zip(rows, buckets, strict=True):
        assert row["member_id"] == maya["id"] and row["start"] == bucket["start"]
        assert int(row["due"]) == bucket["due"] and int(row["done"]) == bucket["done"]
    exported = admin_client.get("/v1/reports/exports", params=query | {"report": "completion"})
    assert exported.status_code == 200 and exported.text == as_csv.text
