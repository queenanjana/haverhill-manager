"""Recurrence (REQ-013): RFC 5545 rules expanded in household wall-clock time with dateutil, stored in UTC.

Rules expand on local times so that a 07:00 chore stays at 07:00 across daylight-saving changes. Minutely and
hourly rules can be limited to an active window of local times (e.g. 08:00 to 20:00).
"""

from collections.abc import Iterator
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from dateutil.rrule import rrule, rrulestr

from core.problems import ProblemError
from scheduling.services.timing import household_zone

HORIZON = timedelta(days=60)
ALLOWED = {"MINUTELY", "HOURLY", "DAILY", "WEEKLY", "MONTHLY"}
MIN_MINUTELY_INTERVAL = 5
FORBIDDEN_PARTS = ("DTSTART", "UNTIL", "BYSECOND")


def _invalid(message: str) -> ProblemError:
    return ProblemError(422, "One or more fields are invalid.", errors=[{"field": "rrule", "message": message}])


def _parts(rule: str) -> dict[str, str]:
    parts: dict[str, str] = {}
    for chunk in rule.removeprefix("RRULE:").split(";"):
        key, _, value = chunk.partition("=")
        if not key or not value:
            raise _invalid("Write the rule as KEY=VALUE pairs, e.g. FREQ=WEEKLY;BYDAY=MO.")
        parts[key.strip().upper()] = value.strip().upper()
    return parts


def validate(rule: str) -> str:
    """Normalize and check a rule; 422 for unsupported frequencies or minutely intervals under 5 minutes."""
    parts = _parts(rule)
    freq = parts.get("FREQ")
    if freq not in ALLOWED:
        raise _invalid(f"Unsupported frequency {freq or '(none)'}.")
    for key in FORBIDDEN_PARTS:
        if key in parts:
            raise _invalid(f"{key} is not allowed in the rule; use start_at and rrule_until.")
    interval = parts.get("INTERVAL", "1")
    if not interval.isdigit() or int(interval) < 1:
        raise _invalid("INTERVAL must be a positive whole number.")
    if freq == "MINUTELY" and int(interval) < MIN_MINUTELY_INTERVAL:
        raise _invalid("Repeating every minute is limited to every 5 minutes or more.")
    normalized = ";".join(f"{k}={v}" for k, v in parts.items())
    try:
        rrulestr(normalized, dtstart=datetime(2026, 1, 1))
    except (ValueError, TypeError) as error:
        raise _invalid(f"The rule could not be read: {error}.") from error
    return normalized


def until_from_date(day: date) -> datetime:
    """An end date means "through the end of that local day"."""
    end = datetime.combine(day + timedelta(days=1), time(0, 0), tzinfo=household_zone())
    return end.astimezone(UTC) - timedelta(milliseconds=1)


def _local(at: datetime) -> datetime:
    return at.astimezone(household_zone()).replace(tzinfo=None)


def _in_window(local: datetime, start: str | None, end: str | None) -> bool:
    if not start or not end:
        return True
    clock = local.strftime("%H:%M")
    return start <= clock <= end if start <= end else clock >= start or clock <= end


def expand(spec: dict[str, Any], first: datetime, until: datetime) -> Iterator[tuple[int, datetime]]:
    """Yield (series index, UTC start) for each occurrence of the rule from `first` up to `until` (inclusive).

    `spec` holds rrule, rrule_until, active_window_start and active_window_end. The index counts every
    occurrence of the series from its first one, which rotation uses to take turns.
    """
    zone = household_zone()
    start = _local(first).replace(microsecond=0)  # dateutil drops sub-second precision from dtstart
    rule: rrule = rrulestr(spec["rrule"], dtstart=start)  # type: ignore[assignment]
    limit = until if spec.get("rrule_until") is None else min(until, spec["rrule_until"])
    freq = _parts(spec["rrule"])["FREQ"]
    windowed = freq in ("MINUTELY", "HOURLY")
    index = 0
    for local in rule:
        at = local.replace(tzinfo=zone).astimezone(UTC) + timedelta(microseconds=first.microsecond)
        if at > limit:
            return
        if windowed and not _in_window(local, spec.get("active_window_start"), spec.get("active_window_end")):
            continue
        yield index, at
        index += 1
