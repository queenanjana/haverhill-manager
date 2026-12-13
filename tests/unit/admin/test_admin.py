"""Unit tests for the administrator pages (REQ-018, REQ-025 to REQ-029, REQ-035)."""

from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import pytest
from admin_console.models import Backup
from admin_console.services import backups
from django.core import mail
from django.test import Client, override_settings

from accounts.models import User
from core.clock import now
from core.models import AuditEvent, Setting
from core.settings_service import get_setting, set_setting
from notifications.models import Notification
from tests.unit.conftest import PASSWORD, sign_in

JSON = "application/json"


@pytest.fixture
def admin(client: Client, make_user: Callable[..., User]) -> Client:
    make_user()
    sign_in(client)
    return client


def actions() -> list[str]:
    return list(AuditEvent.objects.order_by("created_at", "pk").values_list("action", flat=True))


@pytest.mark.req("REQ-025")
def test_disable_ends_sessions_and_refuses_sign_in(admin: Client, make_user: Callable[..., User]) -> None:
    guardian = make_user(email="mom@example.com", role="guardian")
    theirs = Client()
    sign_in(theirs, "mom@example.com")
    assert theirs.get("/v1/me").status_code == 200
    changed = admin.patch(f"/v1/admin/users/{guardian.pk}", {"status": "disabled"}, content_type=JSON)
    assert changed.status_code == 200 and changed.json()["status"] == "disabled"
    assert theirs.get("/v1/me").status_code == 401
    again = Client().post(
        "/v1/auth/sessions", {"identifier": "mom@example.com", "password": PASSWORD}, content_type=JSON
    )
    assert again.status_code == 401
    assert "user.disabled" in actions() and "auth.sign_in_failed" in actions()


@pytest.mark.req("REQ-025")
def test_last_admin_cannot_be_removed(admin: Client, make_user: Callable[..., User]) -> None:
    me = User.objects.get(email="admin@example.com")
    for change in ({"role": "guardian"}, {"status": "disabled"}):
        response = admin.patch(f"/v1/admin/users/{me.pk}", change, content_type=JSON)
        assert response.status_code == 409 and response["Content-Type"] == "application/problem+json"
    other = make_user(email="dad@example.com", role="admin")
    assert admin.patch(f"/v1/admin/users/{other.pk}", {"role": "guardian"}, content_type=JSON).status_code == 200
    assert admin.patch(f"/v1/admin/users/{me.pk}", {"status": "pending"}, content_type=JSON).status_code == 422
    listed = admin.get("/v1/admin/users").json()["data"]
    assert {u["email"] for u in listed} == {"admin@example.com", "dad@example.com"}
    assert "user.role_changed" in actions()


@pytest.mark.req("REQ-007")
def test_admin_pages_are_admin_only(client: Client, make_user: Callable[..., User]) -> None:
    make_user(email="mom@example.com", role="guardian")
    sign_in(client, "mom@example.com")
    for path in (
        "/v1/admin/users",
        "/v1/admin/settings",
        "/v1/admin/audit-events",
        "/v1/admin/notifications",
        "/v1/admin/backups",
    ):
        assert client.get(path).status_code == 403


@pytest.mark.req("REQ-026")
def test_settings_hide_secrets_and_zone_change_regenerates(admin: Client, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr("admin_console.services.settings_admin.regenerate_all", lambda: calls.append("regen"))
    body = admin.get("/v1/admin/settings").json()
    assert body["household_timezone"] == "America/Edmonton" and "password" not in str(body).lower()
    with override_settings(TWILIO_AUTH_TOKEN="hunter2", SMS_GATEWAY_TOKEN="hunter3"):
        assert "hunter" not in admin.get("/v1/admin/settings").content.decode()
    changed = admin.patch(
        "/v1/admin/settings", {"household_timezone": "America/Toronto", "backup_time": "02:30"}, content_type=JSON
    )
    assert changed.status_code == 200 and changed.json()["backup_time"] == "02:30"
    assert calls == ["regen"] and get_setting("household_timezone") == "America/Toronto"
    assert admin.patch("/v1/admin/settings", {"household_timezone": "Mars/Base"}, content_type=JSON).status_code == 422
    assert admin.patch("/v1/admin/settings", {"trusted_device_days": 31}, content_type=JSON).status_code == 422
    assert admin.patch("/v1/admin/settings", {"allowed_networks": []}, content_type=JSON).status_code == 422
    assert AuditEvent.objects.filter(action="settings.changed").count() == 1


@pytest.mark.req("REQ-035")
def test_sms_provider_switch(admin: Client) -> None:
    assert admin.patch("/v1/admin/settings", {"sms_provider": "twilio"}, content_type=JSON).status_code == 422
    with override_settings(SMS_GATEWAY_URL="http://gateway.test/send"):
        assert (
            admin.patch("/v1/admin/settings", {"sms_provider": "android_gateway"}, content_type=JSON).status_code == 200
        )
        assert admin.get("/v1/me").json()["sms_enabled"] is True
    assert admin.patch("/v1/admin/settings", {"sms_provider": "none"}, content_type=JSON).status_code == 200
    invite = {"channel": "sms", "destination": "+14035550142", "role": "member", "display_name": "Maya"}
    assert admin.post("/v1/invitations", invite, content_type=JSON).status_code == 422


@pytest.mark.req("REQ-026")
def test_test_messages_report_success_or_error(admin: Client) -> None:
    mail.outbox.clear()
    sent = admin.post(
        "/v1/admin/test-messages", {"channel": "email", "destination": "x@example.com"}, content_type=JSON
    )
    assert sent.json() == {"delivered": True, "provider_ref": None, "error": None}
    assert mail.outbox[-1].to == ["x@example.com"]
    failed = admin.post("/v1/admin/test-messages", {"channel": "sms", "destination": "+14035550142"}, content_type=JSON)
    assert failed.status_code == 200 and failed.json()["delivered"] is False and failed.json()["error"]
    me = User.objects.get(email="admin@example.com")
    telegram = admin.post("/v1/admin/test-messages", {"channel": "telegram", "destination": me.pk}, content_type=JSON)
    assert telegram.json() == {"delivered": False, "provider_ref": None, "error": "Telegram is not linked"}
    bad = admin.post("/v1/admin/test-messages", {"channel": "push", "destination": "nobody"}, content_type=JSON)
    assert bad.status_code == 422


@pytest.mark.req("REQ-027")
def test_audit_records_and_filters(admin: Client, make_user: Callable[..., User]) -> None:
    Client().post("/v1/auth/sessions", {"identifier": "admin@example.com", "password": "wrong"}, content_type=JSON)
    invite = {"channel": "email", "destination": "kid@example.com", "role": "member", "display_name": "Maya"}
    created = admin.post("/v1/invitations", invite, content_type=JSON).json()
    rows = admin.get("/v1/admin/audit-events").json()["data"]
    assert [r["action"] for r in rows][:3] == ["invitation.created", "auth.sign_in_failed", "auth.sign_in"]
    assert (
        rows[0]["target_id"] == created["id"] and rows[0]["ip"] == "127.0.0.1" and rows[0]["created_at"].endswith("Z")
    )
    me = User.objects.get(email="admin@example.com").pk
    only = admin.get("/v1/admin/audit-events", {"action": "auth.*", "actor_user_id": me}).json()["data"]
    assert {r["action"] for r in only} == {"auth.sign_in", "auth.sign_in_failed"}


@pytest.mark.req("REQ-028")
@pytest.mark.django_db(transaction=True)  # an SQLite online backup cannot copy from inside an open transaction
def test_backup_on_request_and_prune(admin: Client, tmp_path: Path) -> None:
    with override_settings(BACKUP_DIR=str(tmp_path)):
        response = admin.post("/v1/admin/backups", {}, content_type=JSON)
        assert response.status_code == 202
        listed = admin.get("/v1/admin/backups").json()["data"]
        assert listed[0]["status"] == "done" and listed[0]["file_name"].startswith("backup_")
        assert len(listed[0]["file_name"]) == len("backup_20261212191500000.db")
        download = admin.get(f"/v1/admin/backups/{listed[0]['id']}/file")
        assert download.status_code == 200 and download["Content-Type"] == "application/octet-stream"
        assert b"".join(download.streaming_content)  # type: ignore[attr-defined]  # FileResponse streams.startswith(b"SQLite format 3")
        Backup.objects.update(created_at=now() - timedelta(days=31))
        assert backups.prune() == 1 and list(tmp_path.iterdir()) == []


@pytest.mark.req("REQ-028")
def test_nightly_backup_once_per_day(db: None, tmp_path: Path) -> None:
    set_setting("backup_time", "00:00")
    assert backups.nightly_due() is True and backups.nightly_due() is False
    set_setting("backup_time", "23:59")
    Setting.objects.filter(key=backups.LAST_NIGHTLY).delete()
    assert backups.nightly_due() is (now().strftime("%H:%M") >= "23:59")


@pytest.mark.req("REQ-029")
@pytest.mark.req("REQ-018")
def test_delivery_log_lists_failures(admin: Client, make_user: Callable[..., User]) -> None:
    from scheduling.models import Item, Occurrence

    item = Item.objects.create(type="reminder", title="Water", start_at=now(), created_by=User.objects.first())
    occurrence = Occurrence.objects.create(item=item, scheduled_at=now(), status="pending")
    user = User.objects.get(email="admin@example.com")
    for status, error in (("failed", "SMTP down"), ("sent", "")):
        Notification.objects.create(occurrence=occurrence, user=user, channel="email", send_at=now(), status=status,
                                    error=error, attempt=4, repeat=0 if status == "failed" else 1)  # fmt: skip
    rows = admin.get("/v1/admin/notifications", {"status": "failed"}).json()["data"]
    assert [(r["status"], r["error"], r["title"], r["attempt"]) for r in rows] == [("failed", "SMTP down", "Water", 4)]


@pytest.mark.req("REQ-018")
@override_settings(NOTIFICATION_BACKOFF_SECONDS="1,2,3")
def test_backoff_can_be_shortened() -> None:
    from notifications.services.deliver import backoff

    assert [d.total_seconds() for d in backoff()] == [1.0, 2.0, 3.0]
