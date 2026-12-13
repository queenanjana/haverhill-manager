"""Points endpoints (REQ-038, REQ-039): everyone reads the members they can see; guardians and admins write."""

from datetime import date

from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from core.pagination import paginate
from core.permissions import IsGuardianOrAdmin
from core.problems import ProblemError
from rewards.serializers import EntrySerializer, RewardSettingsSerializer
from rewards.services import ledger
from rewards.services import settings as reward_settings


def _user(request: Request) -> User:
    assert isinstance(request.user, User)
    return request.user


def _date(request: Request, name: str) -> date | None:
    raw = request.query_params.get(name)
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ProblemError(422, "One or more fields are invalid.",
                           errors=[{"field": name, "message": "Use a date like 2026-12-12."}]) from None  # fmt: skip


class BalancesView(APIView):
    def get(self, request: Request) -> Response:
        return Response({"data": ledger.balances(_user(request))})


class LedgerEntriesView(APIView):
    def get_permissions(self) -> list[BasePermission]:
        return [IsGuardianOrAdmin()] if self.request.method == "POST" else [IsAuthenticated()]

    def get(self, request: Request) -> Response:
        rows = ledger.entries(_user(request), request.query_params.get("member_id"), _date(request, "from"),
                              _date(request, "to"))  # fmt: skip
        return Response(paginate(request, rows, ledger.render))

    def post(self, request: Request) -> Response:
        data = EntrySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(ledger.render(ledger.add(_user(request), data.validated_data)), status=201)


class RewardSettingsView(APIView):
    def get_permissions(self) -> list[BasePermission]:
        return [IsGuardianOrAdmin()] if self.request.method == "PATCH" else [IsAuthenticated()]

    def get(self, request: Request) -> Response:
        return Response(reward_settings.current())

    def patch(self, request: Request) -> Response:
        data = RewardSettingsSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(reward_settings.update(data.validated_data))
