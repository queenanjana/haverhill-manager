"""Practice trends (REQ-022): minutes practised, target minutes of practice tasks and session count per
household-local period, per member. Unscheduled sessions count like any other (REQ-017)."""

from collections import defaultdict
from datetime import date
from typing import Any

from members.models import Member
from scheduling.models import Occurrence, PracticeSession
from scheduling.services.timing import household_zone

from reports.services.periods import Range, bucket_start


def report(span: Range, members: list[Member], instrument: str | None) -> dict[str, Any]:
    allowed = {m.pk for m in members}
    totals: dict[str, dict[date, dict[str, int]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    sessions = PracticeSession.objects.filter(
        member_id__in=allowed, started_at__gte=span.utc_from, started_at__lt=span.utc_to
    )
    tasks = Occurrence.objects.filter(
        item__type="task", item__parent_item__isnull=True, item__instrument__isnull=False,
        scheduled_at__gte=span.utc_from, scheduled_at__lt=span.utc_to,
    ).exclude(item__instrument="").exclude(status="skipped").select_related("item").prefetch_related("item__assignees")  # fmt: skip
    if instrument:
        sessions = sessions.filter(instrument__iexact=instrument)
        tasks = tasks.filter(item__instrument__iexact=instrument)
    for session in sessions:
        start = bucket_start(span.local_date(session.started_at), span.interval)
        totals[session.member_id][start]["minutes"] += session.duration_minutes
        totals[session.member_id][start]["sessions"] += 1
    for occurrence in tasks:
        owners = (
            [occurrence.member_id] if occurrence.member_id else [a.member_id for a in occurrence.item.assignees.all()]
        )
        start = bucket_start(occurrence.due_date or span.local_date(occurrence.scheduled_at), span.interval)
        for owner in owners:
            if owner in allowed:
                totals[owner][start]["target_minutes"] += occurrence.item.target_minutes or 0
    return {
        "from": span.start.isoformat(),
        "to": span.end.isoformat(),
        "interval": span.interval,
        "group_by": "member",
        "instrument": instrument or None,
        "timezone": str(household_zone()),
        "series": [
            {
                "group": {"member_id": m.pk, "label": m.display_name},
                "buckets": [
                    {
                        "start": start.isoformat(),
                        "minutes": totals[m.pk].get(start, {}).get("minutes", 0),
                        "target_minutes": totals[m.pk].get(start, {}).get("target_minutes", 0),
                        "sessions": totals[m.pk].get(start, {}).get("sessions", 0),
                    }
                    for start in span.buckets()
                ],
            }
            for m in members
            if not m.archived_at or m.pk in totals
        ],
    }
