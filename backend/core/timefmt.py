"""UTC timestamp formatting and parsing (dev-standards: ISO 8601 with milliseconds and a literal Z)."""

import logging
from datetime import UTC, datetime


def utc_stamp(dt: datetime) -> str:
    """2026-12-05T18:49:12.345Z (truncated to milliseconds)."""
    if dt.tzinfo is None:
        raise ValueError("naive datetime")
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def utc_compact(dt: datetime) -> str:
    """20261205184912345."""
    if dt.tzinfo is None:
        raise ValueError("naive datetime")
    return dt.astimezone(UTC).strftime("%Y%m%d%H%M%S%f")[:-3]


def parse_utc(value: str) -> datetime:
    """Parse an ISO 8601 timestamp that carries a zone; naive values are rejected."""
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError(f"Timestamp without zone: {value}")
    return dt.astimezone(UTC)


class UtcFormatter(logging.Formatter):
    """Log lines stamped in UTC with milliseconds."""

    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:  # noqa: N802
        return utc_stamp(datetime.fromtimestamp(record.created, UTC))
