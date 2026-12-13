"""My account (REQ-010): profile and verified contact changes, password, trusted devices."""

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import TrustedDevice, User
from accounts.serializers import MeUpdateSerializer, PasswordChangeSerializer
from accounts.services import account, mfa
from accounts.services.profile import user_profile
from accounts.services.secrets_util import hash_token
from accounts.services.sessions import TRUSTED_COOKIE
from core import audit
from core.pagination import paginate
from core.problems import ProblemError
from core.timefmt import utc_stamp


def _user(request: Request) -> User:
    assert isinstance(request.user, User)
    return request.user


class MeView(APIView):
    """GET /v1/me; PATCH /v1/me → 200 profile, or 202 with a challenge when an email or mobile number changes."""

    def get(self, request: Request) -> Response:
        return Response(user_profile(_user(request)))

    def patch(self, request: Request) -> Response:
        data = MeUpdateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = _user(request)
        challenge = account.update(user, data.validated_data)
        if challenge is not None:
            return Response(mfa.challenge_body(challenge), status=202)
        return Response(user_profile(user))


class MyPasswordView(APIView):
    """PUT /v1/me/password."""

    def put(self, request: Request) -> Response:
        data = PasswordChangeSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        account.change_password(
            request._request,
            _user(request),
            data.validated_data["current_password"],
            data.validated_data["new_password"],
        )
        user = _user(request)
        audit.record("user.password_changed", actor_id=user.pk, target_type="user", target_id=user.pk,
                     ip=audit.address(request._request))  # fmt: skip
        return Response(status=204)


class TrustedDevicesView(APIView):
    """GET /v1/me/trusted-devices."""

    def get(self, request: Request) -> Response:
        current_hash = (
            hash_token(request.COOKIES.get(TRUSTED_COOKIE, "")) if request.COOKIES.get(TRUSTED_COOKIE) else ""
        )

        def render(device: TrustedDevice) -> dict[str, object]:
            return {
                "id": device.pk,
                "label": device.label,
                "current": device.token_hash == current_hash,
                "last_used_at": utc_stamp(device.last_used_at),
                "expires_at": utc_stamp(device.expires_at),
                "created_at": utc_stamp(device.created_at),
            }

        return Response(paginate(request, TrustedDevice.objects.filter(user=_user(request)), render))


class TrustedDeviceView(APIView):
    """DELETE /v1/me/trusted-devices/{device_id}: another user's device is not found (REQ-007)."""

    def delete(self, request: Request, device_id: str) -> Response:
        deleted, _ = TrustedDevice.objects.filter(pk=device_id, user=_user(request)).delete()
        if not deleted:
            raise ProblemError(404, "Not found.")
        return Response(status=204)
