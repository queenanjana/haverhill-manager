"""Administrator endpoints under /v1/admin (REQ-025 to REQ-029, REQ-035). Administrators only."""

from typing import Any

from django.http import FileResponse
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from admin_console import tasks
from admin_console.models import Backup
from admin_console.serializers import SettingsPatchSerializer, TestMessageSerializer, UserPatchSerializer
from admin_console.services import backups, settings_admin, test_messages, users
from core.idempotency import idempotent
from core.models import AuditEvent
from core.pagination import paginate
from core.permissions import IsAdmin
from core.problems import ProblemError
from core.timefmt import utc_stamp
from notifications.models import Notification


def _actor(request: Request) -> User:
    assert isinstance(request.user, User)
    return request.user


class AdminView(APIView):
    permission_classes = [IsAdmin]


class UsersView(AdminView):
    def get(self, request: Request) -> Response:
        rows = User.objects.all()
        if request.query_params.get("status"):
            rows = rows.filter(status=request.query_params["status"])
        return Response(paginate(request, rows, users.render))


class UserView(AdminView):
    def patch(self, request: Request, user_id: str) -> Response:
        data = UserPatchSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = users.update(_actor(request), users.find(user_id), data.validated_data, request._request)
        return Response(users.render(user))


class SessionRevocationsView(AdminView):
    def post(self, request: Request, user_id: str) -> Response:
        users.end_sessions(_actor(request), users.find(user_id), request._request)
        return Response(status=204)


class SettingsView(AdminView):
    def get(self, request: Request) -> Response:
        return Response(settings_admin.current())

    def patch(self, request: Request) -> Response:
        data = SettingsPatchSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(settings_admin.update(_actor(request), data.validated_data, request._request))


class TestMessagesView(AdminView):
    def post(self, request: Request) -> Response:
        data = TestMessageSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(test_messages.send(data.validated_data["channel"], data.validated_data["destination"]))


def _audit(row: AuditEvent) -> dict[str, Any]:
    return {
        "id": row.pk,
        "actor_user_id": row.actor_user_id,
        "action": row.action,
        "target_type": row.target_type,
        "target_id": row.target_id,
        "ip": row.ip,
        "metadata": row.metadata,
        "created_at": utc_stamp(row.created_at),
    }


class AuditEventsView(AdminView):
    """Newest first (UUIDv7 keys are time-ordered), filterable by action (or prefix with `*`) and actor."""

    def get(self, request: Request) -> Response:
        rows = AuditEvent.objects.all()
        action = request.query_params.get("action")
        if action:
            rows = rows.filter(action__startswith=action[:-1]) if action.endswith("*") else rows.filter(action=action)
        if request.query_params.get("actor_user_id"):
            rows = rows.filter(actor_user_id=request.query_params["actor_user_id"])
        return Response(paginate(request, rows, _audit))


def _delivery(row: Notification) -> dict[str, Any]:
    return {
        "id": row.pk,
        "occurrence_id": row.occurrence_id,
        "title": row.occurrence.item.title,
        "user_id": row.user_id,
        "channel": row.channel,
        "repeat": row.repeat,
        "status": row.status,
        "attempt": row.attempt,
        "send_at": utc_stamp(row.send_at),
        "sent_at": utc_stamp(row.sent_at) if row.sent_at else None,
        "provider_ref": row.provider_ref or None,
        "error": row.error or None,
        "created_at": utc_stamp(row.created_at),
    }


class NotificationsView(AdminView):
    def get(self, request: Request) -> Response:
        rows = Notification.objects.select_related("occurrence__item")
        for name in ("status", "channel", "user_id", "occurrence_id"):
            if request.query_params.get(name):
                rows = rows.filter(**{name: request.query_params[name]})
        return Response(paginate(request, rows, _delivery))


def _backup(row: Backup) -> dict[str, Any]:
    return {
        "id": row.pk,
        "file_name": row.file_name,
        "size_bytes": row.size_bytes,
        "status": row.status,
        "trigger": row.trigger,
        "error": row.error,
        "created_at": utc_stamp(row.created_at),
        "completed_at": utc_stamp(row.completed_at) if row.completed_at else None,
    }


class BackupsView(AdminView):
    def get(self, request: Request) -> Response:
        return Response(paginate(request, Backup.objects.all(), _backup))

    @idempotent
    def post(self, request: Request) -> Response:
        backup = backups.request(_actor(request).pk)
        tasks.backup_database(backup.pk)
        return Response(_backup(backup), status=202, headers={"Location": f"/v1/admin/backups/{backup.pk}"})


class BackupFileView(AdminView):
    def get(self, request: Request, backup_id: str) -> FileResponse:
        backup = Backup.objects.filter(pk=backup_id).first()
        path = backups.path_of(backup) if backup is not None else None
        if path is None:
            raise ProblemError(404, "Not found.")
        return FileResponse(
            path.open("rb"), as_attachment=True, filename=path.name, content_type="application/octet-stream"
        )
