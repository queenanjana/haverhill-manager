"""Notification settings for the signed-in user (REQ-019, REQ-020, REQ-033, REQ-034)."""

from django.conf import settings
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from core.problems import ProblemError
from notifications.clients import webpush
from notifications.models import NtfySubscription, PushSubscription
from notifications.serializers import NtfySubscriptionSerializer, PreferencesSerializer, PushSubscriptionSerializer
from notifications.services import channels, subscriptions, telegram_bot


def _user(request: Request) -> User:
    assert isinstance(request.user, User)
    return request.user


class PreferencesView(APIView):
    """GET / PUT /v1/me/notification-preferences: channels per kind of item, and quiet hours."""

    def get(self, request: Request) -> Response:
        return Response(channels.preferences(_user(request)))

    def put(self, request: Request) -> Response:
        data = PreferencesSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(channels.save_preferences(_user(request), data.validated_data))


class PushConfigView(APIView):
    """GET /v1/push-config: the VAPID public key browsers subscribe with."""

    def get(self, request: Request) -> Response:
        return Response({"enabled": webpush.enabled(), "vapid_public_key": settings.VAPID_PUBLIC_KEY or None})


class PushSubscriptionsView(APIView):
    """POST /v1/me/push-subscriptions."""

    def post(self, request: Request) -> Response:
        if not webpush.enabled():
            raise ProblemError(
                409, "Browser push is not set up on this server.", slug="channel-off", title="Channel off"
            )
        data = PushSubscriptionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        row = subscriptions.add_push(_user(request), data.validated_data, request.headers.get("User-Agent", ""))
        return Response(subscriptions.render_push(row), status=201)


class PushSubscriptionView(APIView):
    """DELETE /v1/me/push-subscriptions/{subscription_id}."""

    def delete(self, request: Request, subscription_id: str) -> Response:
        deleted, _ = PushSubscription.objects.filter(pk=subscription_id, user=_user(request)).delete()
        if not deleted:
            raise ProblemError(404, "Not found.")
        return Response(status=204)


class NtfySubscriptionsView(APIView):
    """GET / POST /v1/me/ntfy-subscriptions: a private topic (ntfy app) or a UnifiedPush endpoint."""

    def get(self, request: Request) -> Response:
        rows = NtfySubscription.objects.filter(user=_user(request)).order_by("created_at")
        return Response({"data": [subscriptions.render_ntfy(r) for r in rows], "next_cursor": None, "has_more": False})

    def post(self, request: Request) -> Response:
        data = NtfySubscriptionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        row = subscriptions.add_ntfy(
            _user(request), data.validated_data["platform"], data.validated_data.get("endpoint")
        )
        return Response(subscriptions.render_ntfy(row), status=201)


class NtfySubscriptionView(APIView):
    """DELETE /v1/me/ntfy-subscriptions/{subscription_id}."""

    def delete(self, request: Request, subscription_id: str) -> Response:
        deleted, _ = NtfySubscription.objects.filter(pk=subscription_id, user=_user(request)).delete()
        if not deleted:
            raise ProblemError(404, "Not found.")
        return Response(status=204)


class TelegramLinksView(APIView):
    """POST /v1/me/telegram-links: a one-time link to the bot, valid for 15 minutes."""

    def post(self, request: Request) -> Response:
        return Response(telegram_bot.start_linking(_user(request)), status=201)


class TelegramLinkView(APIView):
    """DELETE /v1/me/telegram-links/current."""

    def delete(self, request: Request) -> Response:
        telegram_bot.unlink(_user(request))
        return Response(status=204)
