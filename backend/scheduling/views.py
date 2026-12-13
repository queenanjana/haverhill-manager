"""Items and occurrences endpoints (REQ-012, REQ-015, REQ-016, REQ-040, REQ-041, REQ-042)."""

import base64
import json
from typing import Any

from django.db.models import Q
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from core.idempotency import idempotent
from core.pagination import page_size, paginate
from core.problems import ProblemError
from core.timefmt import parse_utc, utc_stamp
from scheduling.serializers import (
    AcknowledgementSerializer,
    CompletionSerializer,
    ItemSerializer,
    OccurrencePatchSerializer,
    ReasonSerializer,
)
from scheduling.services import generation, items, occurrences
from scheduling.services.access import find_item, find_occurrence, visible_items, visible_occurrences
from scheduling.services.render import item_etag, occurrence_etag, render_item, render_occurrence


def _user(request: Request) -> User:
    assert isinstance(request.user, User)
    return request.user


def _item_response(item: Any, status: int = 200, location: bool = False) -> Response:
    headers = {"ETag": item_etag(item)}
    if location:
        headers["Location"] = f"/v1/items/{item.pk}"
    return Response(render_item(item), status=status, headers=headers)


def _occurrence_response(occurrence: Any, status: int = 200) -> Response:
    occurrence.refresh_from_db()
    return Response(
        render_occurrence(occurrence, can_act=True), status=status, headers={"ETag": occurrence_etag(occurrence)}
    )


class ItemsView(APIView):
    def get(self, request: Request) -> Response:
        rows = visible_items(_user(request))
        params = request.query_params
        rows = (
            rows.filter(parent_item_id=params["parent_item_id"])
            if "parent_item_id" in params
            else rows.filter(parent_item__isnull=True)
        )
        if params.get("type"):
            rows = rows.filter(type__in=params["type"].split(","))
        if params.get("member_id"):
            rows = rows.filter(assignees__member_id=params["member_id"])
        if params.get("archived") != "true":
            rows = rows.filter(archived_at__isnull=True)
        return Response(paginate(request, rows.distinct(), render_item))

    def post(self, request: Request) -> Response:
        data = ItemSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return _item_response(items.create(_user(request), data.validated_data), status=201, location=True)


class ItemView(APIView):
    def get(self, request: Request, item_id: str) -> Response:
        return _item_response(find_item(_user(request), item_id))

    def patch(self, request: Request, item_id: str) -> Response:
        item = find_item(_user(request), item_id)
        data = ItemSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        if "type" in data.validated_data and data.validated_data["type"] != item.type:
            raise items.invalid("type", "An item's kind cannot change.")
        updated = items.update(_user(request), item, data.validated_data, request.headers.get("If-Match"))
        return _item_response(updated)

    def delete(self, request: Request, item_id: str) -> Response:
        items.archive(_user(request), find_item(_user(request), item_id))
        return Response(status=204)


def _range(request: Request) -> tuple[Any, Any]:
    try:
        start, end = parse_utc(request.query_params["from"]), parse_utc(request.query_params["to"])
    except (KeyError, ValueError) as exc:
        raise ProblemError(
            422,
            "One or more fields are invalid.",
            errors=[
                {"field": "from", "message": "Give from and to as UTC timestamps such as 2026-12-13T06:00:00.000Z."}
            ],
        ) from exc
    if end <= start or (end - start).days > 400:
        raise ProblemError(
            422, "One or more fields are invalid.", errors=[{"field": "to", "message": "Use a range up to 400 days."}]
        )
    return start, end


def _cursor(value: str) -> tuple[Any, str]:
    try:
        decoded = json.loads(base64.urlsafe_b64decode(value + "=" * (-len(value) % 4)))
        return parse_utc(decoded["s"]), str(decoded["i"])
    except (ValueError, KeyError, TypeError) as exc:
        raise ProblemError(
            422, "One or more fields are invalid.", errors=[{"field": "cursor", "message": "Invalid cursor."}]
        ) from exc


class OccurrencesView(APIView):
    """GET /v1/occurrences: what the user may see in a range, ordered by time, paginated by cursor."""

    def get(self, request: Request) -> Response:
        generation.extend_all()  # once per household day, if the job has not already
        occurrences.sweep_overdue()
        start, end = _range(request)
        params = request.query_params
        rows = visible_occurrences(_user(request)).filter(scheduled_at__gte=start, scheduled_at__lt=end)
        if params.get("member_id"):
            member = params["member_id"]  # shared (`any`) occurrences count for each of their assignees
            rows = rows.filter(
                Q(member_id=member) | Q(member__isnull=True, item__assignees__member_id=member)
            ).distinct()
        if params.get("type"):
            rows = rows.filter(item__type__in=params["type"].split(","))
        if params.get("status"):
            rows = rows.filter(status__in=params["status"].split(","))
        if params.get("item_id"):
            rows = rows.filter(item_id=params["item_id"])
        if params.get("cursor"):
            at, last = _cursor(params["cursor"])
            rows = rows.filter(Q(scheduled_at__gt=at) | Q(scheduled_at=at, pk__gt=last))
        size = page_size(request)
        page = list(rows.select_related("parent_occurrence__item").order_by("scheduled_at", "pk")[: size + 1])
        has_more = len(page) > size
        page = page[:size]
        cursor = None
        if has_more and page:
            raw = json.dumps({"s": utc_stamp(page[-1].scheduled_at), "i": page[-1].pk}).encode()
            cursor = base64.urlsafe_b64encode(raw).decode().rstrip("=")
        return Response(
            {"data": [render_occurrence(o, can_act=True) for o in page], "next_cursor": cursor, "has_more": has_more}
        )


class OccurrenceView(APIView):
    def get(self, request: Request, occurrence_id: str) -> Response:
        occurrences.sweep_overdue()
        return _occurrence_response(find_occurrence(_user(request), occurrence_id))

    def patch(self, request: Request, occurrence_id: str) -> Response:
        occurrence = find_occurrence(_user(request), occurrence_id)
        if_match = request.headers.get("If-Match")
        if if_match is None:
            raise ProblemError(428, "Send If-Match with the occurrence's ETag.", title="Precondition required")
        if if_match.strip().removeprefix("W/") != occurrence_etag(occurrence):
            raise ProblemError(412, "This changed since you loaded it. Reload and try again.")
        data = OccurrencePatchSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return _occurrence_response(occurrences.reschedule(_user(request), occurrence, data.validated_data))


class CompletionsView(APIView):
    @idempotent
    def post(self, request: Request, occurrence_id: str) -> Response:
        occurrence = find_occurrence(_user(request), occurrence_id)
        data = CompletionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return _occurrence_response(occurrences.complete(_user(request), occurrence, data.validated_data), 201)


class CurrentCompletionView(APIView):
    def delete(self, request: Request, occurrence_id: str) -> Response:
        occurrences.undo_completion(find_occurrence(_user(request), occurrence_id))
        return Response(status=204)


class SkipsView(APIView):
    def post(self, request: Request, occurrence_id: str) -> Response:
        occurrence = find_occurrence(_user(request), occurrence_id)
        data = ReasonSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return _occurrence_response(
            occurrences.skip(occurrence, data.validated_data.get("reason", ""), _user(request)), 201
        )


class CancellationsView(APIView):
    def post(self, request: Request, occurrence_id: str) -> Response:
        occurrence = find_occurrence(_user(request), occurrence_id)
        data = ReasonSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        reason = data.validated_data.get("reason", "")
        return _occurrence_response(occurrences.cancel(_user(request), occurrence, reason), 201)


class AcknowledgementsView(APIView):
    def post(self, request: Request, occurrence_id: str) -> Response:
        occurrence = find_occurrence(_user(request), occurrence_id)
        AcknowledgementSerializer(data=request.data or {}).is_valid(raise_exception=True)
        return _occurrence_response(occurrences.acknowledge(occurrence), 201)
