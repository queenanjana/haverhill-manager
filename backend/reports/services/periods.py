"""Report ranges and buckets (REQ-021, REQ-022): household-local calendar periods keyed by their first date.

Weeks start Monday. `from` and `to` are inclusive calendar dates.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from rest_framework.request import Request
from scheduling.services.timing import household_zone

from core.clock import now
from core.problems import ProblemError

INTERVALS = ("day", "week", "month")
MAX_BUCKETS = 400


def invalid(field: str, message: str) -> ProblemError:
    return ProblemError(422, "One or more fields are invalid.", errors=[{"field": field, "message": message}])


def parse_date(raw: str | None, field: str) -> date:
    try:
        return date.fromisoformat(raw or "")
    except ValueError as exc:
        raise invalid(field, "Use a date like 2026-12-12.") from exc


def today() -> date:
    return now().astimezone(household_zone()).date()


def bucket_start(day: date, interval: str) -> date:
    if interval == "day":
        return day
    if interval == "week":
        return day - timedelta(days=day.weekday())
    return day.replace(day=1)


def next_start(start: date, interval: str) -> date:
    if interval == "day":
        return start + timedelta(days=1)
    if interval == "week":
        return start + timedelta(days=7)
    return (start.replace(day=28) + timedelta(days=4)).replace(day=1)


@dataclass(frozen=True)
class Range:
    start: date
    end: date  # inclusive
    interval: str

    @property
    def utc_from(self) -> datetime:
        return datetime.combine(self.start, time(0, 0), tzinfo=household_zone()).astimezone(UTC)

    @property
    def utc_to(self) -> datetime:
        return datetime.combine(self.end + timedelta(days=1), time(0, 0), tzinfo=household_zone()).astimezone(UTC)

    def buckets(self) -> Iterator[date]:
        start = bucket_start(self.start, self.interval)
        while start <= self.end:
            yield start
            start = next_start(start, self.interval)

    def local_date(self, at: datetime) -> date:
        return at.astimezone(household_zone()).date()


def from_request(request: Request) -> Range:
    params = request.query_params
    start = parse_date(params.get("from"), "from")
    end = parse_date(params.get("to"), "to")
    interval = params.get("interval", "week")
    if interval not in INTERVALS:
        raise invalid("interval", "Use day, week or month.")
    if end < start:
        raise invalid("to", "The range ends before it starts.")
    span = Range(start, end, interval)
    if sum(1 for _ in span.buckets()) > MAX_BUCKETS:
        raise invalid("interval", f"That is more than {MAX_BUCKETS} buckets; use a longer interval.")
    return span
