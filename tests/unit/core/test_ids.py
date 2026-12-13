"""Unit tests for UUIDv7 identifiers (REQ-027: audit events list newest first, by the application clock)."""

from datetime import UTC, datetime

import pytest

from core.ids import uuid7


@pytest.mark.req("REQ-027")
def test_ids_follow_the_given_time() -> None:
    early = uuid7(datetime(2026, 12, 13, tzinfo=UTC))
    late = uuid7(datetime(2027, 1, 11, tzinfo=UTC))
    assert early < late < uuid7(datetime(2027, 1, 12, tzinfo=UTC))
    assert uuid7() < late  # now (2026) is before the shifted time
    assert early[14] == "7"  # version 7
