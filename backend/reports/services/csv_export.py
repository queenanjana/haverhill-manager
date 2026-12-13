"""CSV of any report (REQ-024): a header row, then one row per bucket (series reports) or per entry."""

import csv
import io
from typing import Any

from django.http import HttpResponse

from core.clock import now
from core.timefmt import utc_compact


def _rows(name: str, report: dict[str, Any]) -> tuple[list[str], list[list[Any]]]:
    if name in ("completion", "practice"):
        groups = [s["group"] for s in report["series"]]
        group_keys = list(dict.fromkeys(k for g in groups for k in g))
        bucket_keys = (
            list(report["series"][0]["buckets"][0])
            if report["series"] and report["series"][0]["buckets"]
            else ["start"]
        )
        rows = [
            [s["group"].get(k) for k in group_keys] + [b[k] for k in bucket_keys]
            for s in report["series"]
            for b in s["buckets"]
        ]
        return group_keys + bucket_keys, rows
    entries = report["data"] if name == "streaks" else report["members"]
    keys = list(entries[0]) if entries else ["member_id"]
    if name == "summary":
        keys = ["date", *keys]
        return keys, [[report["date"], *(e[k] for k in keys[1:])] for e in entries]
    return keys, [[e[k] for k in keys] for e in entries]


def _cell(value: Any) -> Any:
    if value is None:
        return ""
    text = str(value)
    # Spreadsheet formula injection: a cell starting with these is shown as text.
    return (
        "'" + text if text[:1] in ("=", "+", "-", "@") and not text.lstrip("-").replace(".", "", 1).isdigit() else value
    )


def response(name: str, report: dict[str, Any]) -> HttpResponse:
    header, rows = _rows(name, report)
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(header)
    writer.writerows([[_cell(v) for v in row] for row in rows])
    reply = HttpResponse(buffer.getvalue(), content_type="text/csv; charset=utf-8")
    reply["Content-Disposition"] = f'attachment; filename="{name}_{utc_compact(now())}.csv"'
    return reply
