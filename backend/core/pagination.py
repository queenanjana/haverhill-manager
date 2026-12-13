"""Cursor lists (spec API conventions): ?cursor=&page_size= → {"data": [...], "next_cursor": ..., "has_more": ...}.

Rows are ordered by their UUIDv7 primary key (time-ordered), newest first; the cursor is the last key returned.
"""

from collections.abc import Callable
from typing import Any

from django.db.models import Model, QuerySet
from rest_framework.request import Request

from core.problems import ProblemError

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200


def page_size(request: Request) -> int:
    raw = request.query_params.get("page_size", str(DEFAULT_PAGE_SIZE))
    if not raw.isdigit() or not 1 <= int(raw) <= MAX_PAGE_SIZE:
        raise ProblemError(
            422,
            "One or more fields are invalid.",
            errors=[{"field": "page_size", "message": f"Use a whole number from 1 to {MAX_PAGE_SIZE}."}],
        )
    return int(raw)


def paginate[M: Model](
    request: Request, queryset: QuerySet[M], render: Callable[[M], dict[str, Any]]
) -> dict[str, Any]:
    size = page_size(request)
    cursor = request.query_params.get("cursor")
    rows = queryset.order_by("-pk")
    if cursor:
        rows = rows.filter(pk__lt=cursor)
    page = list(rows[: size + 1])
    has_more = len(page) > size
    page = page[:size]
    return {
        "data": [render(row) for row in page],
        "next_cursor": str(page[-1].pk) if has_more and page else None,
        "has_more": has_more,
    }
