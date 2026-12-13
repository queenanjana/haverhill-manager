"""Automatic points (REQ-038), evaluated once per member and household-local day or week.

A day is evaluated from 00:15 the next morning, a week (Monday to Sunday) from 00:20 the Monday after. Periods
missed while the server was down are caught up over the last week (days) or two weeks (weeks). Counting
occurrences are the member's own task occurrences whose task counts for rewards; a skip by a guardian or admin is
excused, a skip by the member counts as not done.
"""

import logging
from collections.abc import Iterable
from datetime import UTC, date, datetime, time, timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q
from members.models import Member
from scheduling.models import Occurrence
from scheduling.services.timing import household_zone

from core.clock import now
from rewards.models import PointsEntry, RewardEvaluation
from rewards.services import settings as reward_settings

logger = logging.getLogger(__name__)
DAY_READY = time(0, 15)
WEEK_READY = time(0, 20)
DAYS_BACK = 7
WEEKS_BACK = 2


def local_date(occurrence: Occurrence) -> date:
    if occurrence.due_date is not None:
        return occurrence.due_date
    return occurrence.scheduled_at.astimezone(household_zone()).date()


def excused(occurrence: Occurrence) -> bool:
    if occurrence.status != "skipped":
        return False
    skipper = occurrence.skipped_by
    return skipper is None or skipper.role != "member"  # skips from before this was recorded count as excused


def counting(member: Member, first: date, last: date) -> list[Occurrence]:
    """The member's counting task occurrences due from `first` to `last` (household-local dates, inclusive)."""
    zone = household_zone()
    start = datetime.combine(first, time(0), tzinfo=zone).astimezone(UTC)
    end = datetime.combine(last + timedelta(days=1), time(0), tzinfo=zone).astimezone(UTC)
    rows = (
        Occurrence.objects.filter(member=member, item__type="task", item__counts_for_rewards=True)
        .filter(
            Q(due_date__range=(first, last)) | Q(due_date__isnull=True, scheduled_at__gte=start, scheduled_at__lt=end)
        )
        .select_related("item", "skipped_by")
        .order_by("scheduled_at", "pk")
    )
    return [row for row in rows if first <= local_date(row) <= last and not excused(row)]


def done_on(occurrence: Occurrence, day: date) -> bool:
    if occurrence.status != "done" or occurrence.completed_at is None:
        return False
    return occurrence.completed_at.astimezone(household_zone()).date() == day


def _entry(
    member: Member, kind: str, points: int, first: date, last: date, rows: Iterable[Occurrence], note: str | None
) -> None:
    if points:
        PointsEntry.objects.create(member=member, kind=kind, points=points, period_start=first, period_end=last,
                                   occurrence_ids=[row.pk for row in rows], note=note, created_at=now())  # fmt: skip


def _missed_note(rows: list[Occurrence]) -> str:
    names = ", ".join(f"{row.item.title} ({local_date(row):%a})" for row in rows)
    return f"Missed: {names}"[:500]


def evaluate_day(member: Member, day: date) -> None:
    rows = counting(member, day, day)
    if rows and all(done_on(row, day) for row in rows):
        _entry(member, "daily_reward", reward_settings.current()["daily_reward_points"], day, day, [], None)


def evaluate_week(member: Member, monday: date) -> None:
    sunday = monday + timedelta(days=6)
    rows = counting(member, monday, sunday)
    if not rows:
        return
    points = reward_settings.current()
    not_done = [row for row in rows if row.status != "done"]
    if not not_done:
        _entry(member, "weekly_reward", points["weekly_reward_points"], monday, sunday, [], None)
        return
    _entry(member, "missed_penalty", -points["missed_penalty_points"] * len(not_done), monday, sunday, not_done,
           _missed_note(not_done))  # fmt: skip


def _once(member: Member, period: str, start: date) -> None:
    try:
        with transaction.atomic():
            RewardEvaluation.objects.create(member=member, period=period, period_start=start, evaluated_at=now())
            if period == "day":
                evaluate_day(member, start)
            else:
                evaluate_week(member, start)
    except IntegrityError:
        logger.info("Rewards for %s %s of member %s were already evaluated", period, start, member.pk)


def due_periods(local_now: datetime) -> list[tuple[str, date]]:
    today = local_now.date()
    last_day = today - timedelta(days=1 if local_now.time() >= DAY_READY else 2)
    days = [("day", last_day - timedelta(days=n)) for n in range(DAYS_BACK)]
    this_monday = today - timedelta(days=today.weekday())
    ready = this_monday if (today > this_monday or local_now.time() >= WEEK_READY) else this_monday - timedelta(days=7)
    weeks = [("week", ready - timedelta(days=7 * n)) for n in range(1, WEEKS_BACK + 1)]
    return days + weeks


def evaluate_due() -> int:
    """Evaluate every member's due days and weeks not yet evaluated; returns how many were evaluated."""
    periods = due_periods(now().astimezone(household_zone()))
    oldest = min(start for _, start in periods)
    done = set(
        RewardEvaluation.objects.filter(period_start__gte=oldest).values_list("member_id", "period", "period_start")
    )
    count = 0
    for member in Member.objects.filter(archived_at__isnull=True).order_by("pk"):
        for period, start in periods:
            if (member.pk, period, start) not in done:
                _once(member, period, start)
                count += 1
    return count
