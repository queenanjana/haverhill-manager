"""Staging-only test hooks (HAVERHILL_TEST_HOOKS=1): shift the clock and clear throttles.

Routed only when settings.TEST_HOOKS_ENABLED, which production never sets. Public (no auth) by design,
because acceptance tests use them before any account exists; staging is reachable only from the test host.
"""

from typing import Any

from django.urls import path
from rest_framework import serializers
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from core.clock import OFFSET_KEY, now
from core.models import Setting
from core.timefmt import utc_stamp


class ClockSerializer(serializers.Serializer[dict[str, Any]]):
    offset_seconds = serializers.FloatField()


@api_view(["GET", "PUT", "DELETE"])
@authentication_classes([])
@permission_classes([])
def clock(request: Request) -> Response:
    if request.method == "PUT":
        data = ClockSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        Setting.objects.update_or_create(key=OFFSET_KEY, defaults={"value": data.validated_data["offset_seconds"]})
    elif request.method == "DELETE":
        Setting.objects.filter(key=OFFSET_KEY).delete()
    row = Setting.objects.filter(key=OFFSET_KEY).first()
    return Response({"now": utc_stamp(now()), "offset_seconds": row.value if row else 0})


@api_view(["DELETE"])
@authentication_classes([])
@permission_classes([])
def throttles(request: Request) -> Response:
    from accounts.models import AuthAttempt

    AuthAttempt.objects.all().delete()
    return Response(status=204)


urlpatterns = [
    path("clock", clock),
    path("throttles", throttles),
]
