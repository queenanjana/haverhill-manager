"""Accounts endpoints: sign-in with an enforced second factor, sessions, and invitation and password-setup links."""

from typing import Any

from django.contrib.auth import logout
from django.contrib.auth.hashers import make_password
from django.db import transaction
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import CsrfOnly
from accounts.models import MfaChallenge, User
from accounts.serializers import AcceptanceSerializer, MfaVerificationSerializer, SignInSerializer
from accounts.services import account, invitations, mfa
from accounts.services.identifiers import mask
from accounts.services.passwords import password_problems
from accounts.services.profile import user_profile
from accounts.services.sessions import remember_device, session_expires_at, start_session, trusted_device
from accounts.services.setup_links import open_link
from accounts.services.signin import check_credentials
from core import audit
from core.clock import now
from core.problems import ProblemError
from core.settings_service import get_setting
from core.timefmt import utc_stamp
from notifications.clients.sms import sms_enabled


def client_address(request: Request) -> str:
    return str(request.META.get("HVH_CLIENT_ADDRESS") or request.META.get("REMOTE_ADDR", ""))


def signed_in_body(request: Request, user: User) -> dict[str, Any]:
    expires = session_expires_at(request._request)
    return {"user": user_profile(user), "session_expires_at": utc_stamp(expires) if expires else None}


class PublicView(APIView):
    """Explicit opt-out of authentication (spec auth column P); CSRF still applies to unsafe methods."""

    authentication_classes = [CsrfOnly]
    permission_classes = [AllowAny]


class SignInView(PublicView):
    """POST /v1/auth/sessions: password step. 202 with a challenge, or 200 on a trusted device."""

    def post(self, request: Request) -> Response:
        data = SignInSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = check_credentials(
            data.validated_data["identifier"], data.validated_data["password"], client_address(request)
        )
        device = trusted_device(request._request, user)
        if device is not None:
            device.last_used_at = now()
            device.save(update_fields=["last_used_at"])
            start_session(request._request, user, full_sign_in_at=device.created_at)
            return Response(signed_in_body(request, user), status=200)
        destination = user.mfa_destination()
        channel = user.mfa_channel
        if channel == "sms" and (not sms_enabled() or not destination):
            channel, destination = "email", user.email
        if not destination:
            raise ProblemError(409, "This account has no way to receive a code. Ask an administrator.")
        challenge = mfa.create_challenge("login", channel, destination, user=user)
        return Response(mfa.challenge_body(challenge), status=202)


class MfaVerificationView(PublicView):
    """POST /v1/auth/mfa-verifications: submit a code for any challenge."""

    def post(self, request: Request) -> Response:
        data = MfaVerificationSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        challenge = mfa.verify(data.validated_data["challenge_id"], data.validated_data["code"])
        if challenge.purpose == "login" and challenge.user is not None:
            user = challenge.user
            if not user.is_active:
                raise ProblemError(
                    401,
                    "The email, mobile number or password is not right.",
                    slug="invalid-credentials",
                    title="Sign-in failed",
                )
            start_session(request._request, user, full_sign_in_at=now())
            response = Response(signed_in_body(request, user), status=200)
            if data.validated_data["trust_device"]:
                remember_device(request._request, response, user)
            return response
        if challenge.purpose == "invite":
            invitation = challenge.invitation
            is_setup = invitation is not None and invitation.kind == "setup"
            user = complete_setup(challenge) if is_setup else invitations.accept_new_person(challenge)
            audit.record(
                "invitation.accepted", actor_id=user.pk, target_type="invitation",
                target_id=invitation.pk if invitation else None, ip=audit.address(request._request),
            )  # fmt: skip
            start_session(request._request, user, full_sign_in_at=now())
            return Response(signed_in_body(request, user), status=200)
        if challenge.purpose == "contact_change":
            account.apply_contact_change(challenge)
        return Response(status=204)


@transaction.atomic
def complete_setup(challenge: MfaChallenge) -> User:
    invitation = challenge.invitation
    if invitation is None or invitation.user is None:
        raise ProblemError(410, "This link is no longer valid.", slug="link-gone", title="Link no longer valid")
    user = invitation.user
    user.password = str(challenge.pending.get("password_hash", ""))
    user.status = "active"
    if challenge.pending.get("display_name"):
        user.display_name = str(challenge.pending["display_name"])
    user.save()
    invitation.accepted_at = now()
    invitation.save(update_fields=["accepted_at"])
    return user


class ChallengeResendView(PublicView):
    """POST /v1/auth/mfa-challenges/{challenge_id}/resends."""

    def post(self, request: Request, challenge_id: str) -> Response:
        challenge = MfaChallenge.objects.filter(pk=challenge_id).select_related("user", "invitation").first()
        if challenge is None:
            raise ProblemError(404, "Not found.")
        return Response(mfa.challenge_body(mfa.resend(challenge)), status=202)


class CurrentSessionView(APIView):
    """GET /v1/auth/sessions/current: who am I; DELETE: sign out (REQ-005)."""

    def get(self, request: Request) -> Response:
        assert isinstance(request.user, User)
        return Response(signed_in_body(request, request.user))

    def delete(self, request: Request) -> Response:
        logout(request._request)
        return Response(status=204)


class InvitationTokenView(PublicView):
    """GET /v1/invitation-tokens/{token}: preview a link (404 unknown, 410 expired, revoked or used)."""

    def get(self, request: Request, token: str) -> Response:
        invitation = open_link(token)
        return Response(
            {
                "household_name": get_setting("household_name"),
                "role": invitation.role,
                "display_name": invitation.display_name,
                "destination_hint": mask(invitation.channel, invitation.destination),
                "expires_at": utc_stamp(invitation.expires_at),
            }
        )


class InvitationAcceptanceView(PublicView):
    """POST /v1/invitation-tokens/{token}/acceptances: set a password, then confirm with a code."""

    def post(self, request: Request, token: str) -> Response:
        invitation = open_link(token)
        data = AcceptanceSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        problems = password_problems(data.validated_data["password"])
        if problems:
            raise ProblemError(
                422,
                "One or more fields are invalid.",
                errors=[{"field": "password", "message": text} for text in problems],
            )
        if invitation.kind == "invitation" and invitations.destination_taken(
            invitation.channel, invitation.destination
        ):
            raise ProblemError(409, "Someone already uses that email address or mobile number.")
        pending = {
            "password_hash": make_password(data.validated_data["password"]),
            "display_name": data.validated_data.get("display_name", ""),
        }
        challenge = mfa.create_challenge(
            "invite",
            invitation.channel,
            invitation.destination,
            user=invitation.user,
            invitation=invitation,
            pending=pending,
        )
        return Response(mfa.challenge_body(challenge), status=202)
