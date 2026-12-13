"""Invitation endpoints for administrators (REQ-002) and password reset (REQ-006)."""

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Invitation, User
from accounts.serializers import InvitationSerializer, ResetConfirmSerializer, ResetStartSerializer
from accounts.services import invitations, resets
from accounts.views import PublicView
from core import audit
from core.idempotency import idempotent
from core.pagination import paginate
from core.permissions import IsAdmin


def _actor(request: Request) -> str | None:
    return request.user.pk if isinstance(request.user, User) else None


class InvitationsView(APIView):
    """POST /v1/invitations (invite) and GET /v1/invitations (list); administrators only."""

    permission_classes = [IsAdmin]

    def get(self, request: Request) -> Response:
        rows = Invitation.objects.filter(kind="invitation")
        return Response(paginate(request, rows, invitations.render))

    @idempotent
    def post(self, request: Request) -> Response:
        data = InvitationSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        assert isinstance(request.user, User)
        invitation = invitations.create(data.validated_data, request.user)
        audit.record(
            "invitation.created", actor_id=request.user.pk, target_type="invitation", target_id=invitation.pk,
            ip=audit.address(request._request), channel=invitation.channel, role=invitation.role,
        )  # fmt: skip
        return Response(
            invitations.render(invitation), status=201, headers={"Location": f"/v1/invitations/{invitation.pk}"}
        )


class InvitationView(APIView):
    """DELETE /v1/invitations/{invitation_id}: revoke."""

    permission_classes = [IsAdmin]

    def delete(self, request: Request, invitation_id: str) -> Response:
        invitations.revoke(invitations.find(invitation_id))
        audit.record("invitation.revoked", actor_id=_actor(request), target_type="invitation", target_id=invitation_id,
                     ip=audit.address(request._request))  # fmt: skip
        return Response(status=204)


class InvitationResendView(APIView):
    """POST /v1/invitations/{invitation_id}/resends: a new link; the old one stops working."""

    permission_classes = [IsAdmin]

    @idempotent
    def post(self, request: Request, invitation_id: str) -> Response:
        invitation = invitations.resend(invitations.find(invitation_id))
        audit.record("invitation.resent", actor_id=_actor(request), target_type="invitation", target_id=invitation_id,
                     ip=audit.address(request._request))  # fmt: skip
        return Response(invitations.render(invitation), status=202)


class PasswordResetsView(PublicView):
    """POST /v1/auth/password-resets: 202 for any identifier."""

    def post(self, request: Request) -> Response:
        data = ResetStartSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(resets.start(data.validated_data["identifier"]), status=202)


class PasswordResetConfirmationView(PublicView):
    """POST /v1/auth/password-resets/{reset_id}/confirmations: code plus new password."""

    def post(self, request: Request, reset_id: str) -> Response:
        data = ResetConfirmSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = resets.confirm(reset_id, data.validated_data["code"].strip(), data.validated_data["password"])
        audit.record("user.password_reset", actor_id=user.pk, target_type="user", target_id=user.pk,
                     ip=audit.address(request._request))  # fmt: skip
        return Response(status=204)
