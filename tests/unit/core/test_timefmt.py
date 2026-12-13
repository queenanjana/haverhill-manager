"""Unit tests for UTC formatting and UUIDv7 (dev-standards dates; REQ-010 support)."""

import uuid
from datetime import UTC, datetime, timedelta, timezone

import pytest

from core.ids import uuid7
from core.timefmt import parse_utc, utc_compact, utc_stamp


@pytest.mark.req("REQ-010")
def test_stamp_and_compact_truncate_to_milliseconds() -> None:
    dt = datetime(2026, 12, 5, 18, 49, 12, 345999, tzinfo=UTC)
    assert utc_stamp(dt) == "2026-12-05T18:49:12.345Z"
    assert utc_compact(dt) == "20261205184912345"
    assert utc_stamp(dt.astimezone(timezone(timedelta(hours=-6)))) == "2026-12-05T18:49:12.345Z"


@pytest.mark.req("REQ-010")
def test_parse_rejects_naive() -> None:
    assert parse_utc("2026-12-05T18:49:12.345Z").tzinfo is not None
    with pytest.raises(ValueError):
        parse_utc("2026-12-05T18:49:12")


@pytest.mark.req("REQ-001")
def test_uuid7_version_and_order() -> None:
    first, second = uuid7(), uuid7()
    assert uuid.UUID(first).version == 7
    assert first[:8] <= second[:8]
