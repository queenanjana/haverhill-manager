"""Report endpoints (REQ-021 to REQ-024): JSON by default, CSV with `format=csv` or through /reports/exports."""

from collections.abc import Callable
from typing import Any

from django.http import HttpResponse
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from scheduling.services import occurrences

from accounts.models import User
from reports.services import completion, csv_export, periods, practice, scope, streaks

Builder = Callable[[Request, User], dict[str, Any]]


def _user(request: Request) -> User:
    assert isinstance(request.user, User)
    return request.user


def _members(request: Request, user: User) -> list[Any]:
    return list(scope.members(user, request.query_params.get("member_id")))


def _completion(request: Request, user: User) -> dict[str, Any]:
    params = request.query_params
    span = periods.from_request(request)
    return completion.report(span, _members(request, user), params.get("group_by", "member"), params.get("item_id"))


def _practice(request: Request, user: User) -> dict[str, Any]:
    return practice.report(
        periods.from_request(request), _members(request, user), request.query_params.get("instrument")
    )


def _streaks(request: Request, user: User) -> dict[str, Any]:
    return {"data": streaks.streaks(_members(request, user))}


def _summary(request: Request, user: User) -> dict[str, Any]:
    raw = request.query_params.get("date")
    day = periods.parse_date(raw, "date") if raw else None
    return streaks.summary(_members(request, user), day)


REPORTS: dict[str, Builder] = {
    "completion": _completion,
    "practice": _practice,
    "streaks": _streaks,
    "summary": _summary,
}


def _reply(request: Request, name: str) -> Response | HttpResponse:
    fmt = request.query_params.get("format", "json")
    if fmt not in ("json", "csv"):
        raise periods.invalid("format", "Use json or csv.")
    occurrences.sweep_overdue()  # overdue tasks count as missed, as in the agenda
    report = REPORTS[name](request, _user(request))
    return csv_export.response(name, report) if fmt == "csv" else Response(report)


def report_view(name: str) -> type[APIView]:
    class ReportView(APIView):
        def get(self, request: Request) -> Response | HttpResponse:
            return _reply(request, name)

    ReportView.__name__ = f"{name.title()}ReportView"
    return ReportView


class ExportsView(APIView):
    """GET /v1/reports/exports?report=…: the CSV of any report, same parameters as the report itself."""

    def get(self, request: Request) -> HttpResponse:
        name = request.query_params.get("report", "")
        if name not in REPORTS:
            raise periods.invalid("report", "Use completion, practice, streaks or summary.")
        occurrences.sweep_overdue()
        return csv_export.response(name, REPORTS[name](request, _user(request)))
