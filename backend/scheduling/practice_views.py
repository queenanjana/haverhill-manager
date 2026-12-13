"""Practice log endpoints (REQ-017): GET and POST /v1/practice-sessions."""

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from core.idempotency import idempotent
from core.pagination import paginate
from core.problems import ProblemError
from core.timefmt import parse_utc
from scheduling.serializers import PracticeSessionSerializer
from scheduling.services import practice


def _user(request: Request) -> User:
    assert isinstance(request.user, User)
    return request.user


def _stamp(request: Request, name: str) -> object:
    raw = request.query_params.get(name)
    if raw is None:
        return None
    try:
        return parse_utc(raw)
    except ValueError as exc:
        raise ProblemError(
            422, "One or more fields are invalid.", errors=[{"field": name, "message": "Use a UTC timestamp."}]
        ) from exc


class PracticeSessionsView(APIView):
    def get(self, request: Request) -> Response:
        rows = practice.visible_sessions(_user(request))
        params = request.query_params
        if params.get("member_id"):
            rows = rows.filter(member_id=params["member_id"])
        if params.get("instrument"):
            rows = rows.filter(instrument__iexact=params["instrument"])
        start, end = _stamp(request, "from"), _stamp(request, "to")
        if start is not None:
            rows = rows.filter(started_at__gte=start)
        if end is not None:
            rows = rows.filter(started_at__lt=end)
        return Response(paginate(request, rows, practice.render))

    @idempotent
    def post(self, request: Request) -> Response:
        data = PracticeSessionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        session = practice.log(_user(request), data.validated_data)
        return Response(
            practice.render(session), status=201, headers={"Location": f"/v1/practice-sessions/{session.pk}"}
        )
