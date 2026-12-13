"""Member profiles (REQ-011): everyone lists the profiles they may see; guardians and admins manage them."""

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from core.pagination import paginate
from core.problems import ProblemError
from members.models import Member
from members.serializers import MemberSerializer
from members.services import profiles
from members.services.access import can_see_member, is_parent, visible_member_ids


def _user(request: Request) -> User:
    assert isinstance(request.user, User)
    return request.user


def _forbidden() -> ProblemError:
    return ProblemError(403, "Only a guardian or an administrator can do this.")


def visible_member(request: Request, member_id: str) -> Member:
    member = Member.objects.filter(pk=member_id).first()
    if member is None or not can_see_member(_user(request), member.pk):
        raise ProblemError(404, "Not found.")
    return member


class MembersView(APIView):
    def get(self, request: Request) -> Response:
        rows = Member.objects.all()
        visible = visible_member_ids(_user(request))
        if visible is not None:
            rows = rows.filter(pk__in=visible)
        if request.query_params.get("archived") != "true":
            rows = rows.filter(archived_at__isnull=True)
        return Response(paginate(request, rows, profiles.render))

    def post(self, request: Request) -> Response:
        if not is_parent(_user(request)):
            raise _forbidden()
        data = MemberSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        member = profiles.create(data.validated_data)
        return Response(profiles.render(member), status=201, headers={"Location": f"/v1/members/{member.pk}"})


class MemberView(APIView):
    def get(self, request: Request, member_id: str) -> Response:
        return Response(profiles.render(visible_member(request, member_id)))

    def patch(self, request: Request, member_id: str) -> Response:
        member = visible_member(request, member_id)
        if not is_parent(_user(request)):
            raise _forbidden()
        data = MemberSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        return Response(profiles.render(profiles.update(member, data.validated_data)))

    def delete(self, request: Request, member_id: str) -> Response:
        member = visible_member(request, member_id)
        if not is_parent(_user(request)):
            raise _forbidden()
        profiles.delete(member)
        return Response(status=204)
