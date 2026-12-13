"""Unit tests for reminder delivery (REQ-018, REQ-019, REQ-020, REQ-033, REQ-034, REQ-035)."""

import json
from datetime import timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx
import pytest
import respx
from django.core import mail
from django.test import Client, override_settings
from members.models import Member
from scheduling.models import Occurrence

from core.clock import now
from core.settings_service import set_setting
from notifications.clients import webpush
from notifications.clients.errors import DeliveryError
from notifications.models import Notification, NotificationPreference, NtfySubscription, PushSubscription
from notifications.services import deliver, reminders, telegram_bot
from tests.unit.scheduling.conftest import JSON, create_item, later

NTFY = {"NTFY_BASE_URL": "https://ntfy.test", "NTFY_INTERNAL_URL": "http://ntfy.internal", "NTFY_ADMIN_TOKEN": "t"}
TELEGRAM = {
    "TELEGRAM_BOT_TOKEN": "123:abc",
    "TELEGRAM_BOT_USERNAME": "HaverhillBot",
    "TELEGRAM_API_BASE": "http://tg.test",
}


def queue_and_send() -> list[str]:
    reminders.queue_due()
    handed: list[str] = []
    reminders.dispatch_due(lambda notification_id, delay: handed.append(notification_id))
    for notification_id in handed:
        deliver.send(notification_id)
    return handed


def reminder_now(c: Client, member: Member, **fields: Any) -> dict[str, Any]:
    return create_item(
        c, type="reminder", title="Water the plants", start_at=later(0.01), assignee_member_ids=[member.pk], **fields
    )


@pytest.mark.req("REQ-018")
def test_due_reminder_goes_to_the_member_on_their_channels(parent_client: Client, family: dict[str, Any]) -> None:
    reminder_now(parent_client, family["maya"])
    mail.outbox.clear()
    assert len(queue_and_send()) == 1
    assert mail.outbox[-1].to == ["maya@example.com"] and mail.outbox[-1].subject == "Water the plants"
    assert "/occurrences/" in mail.outbox[-1].body
    assert queue_and_send() == []  # never twice


@pytest.mark.req("REQ-011")
def test_member_without_account_reminds_watchers(parent_client: Client, family: dict[str, Any]) -> None:
    sam = family["sam"]
    sam.watchers.create(user=family["parent"])
    reminder_now(parent_client, sam)
    mail.outbox.clear()
    queue_and_send()
    assert [m.to for m in mail.outbox] == [["parent@example.com"]]


@pytest.mark.req("REQ-018")
def test_repeats_until_acknowledged_or_max(parent_client: Client, family: dict[str, Any]) -> None:
    item = reminder_now(parent_client, family["maya"], repeat_every_minutes=10, repeat_max=2)
    occurrence = Occurrence.objects.get(item_id=item["id"])
    assert [t - occurrence.scheduled_at for t in reminders.repeat_times(occurrence)] == [
        timedelta(0),
        timedelta(minutes=10),
        timedelta(minutes=20),
    ]
    queue_and_send()
    occurrence.scheduled_at = now() - timedelta(minutes=10, seconds=-30)  # the first repeat is due
    occurrence.save()
    Notification.objects.update(send_at=now() - timedelta(minutes=10))
    assert len(queue_and_send()) == 1
    occurrence.status = "acknowledged"
    occurrence.save()
    occurrence.scheduled_at = now() - timedelta(minutes=20, seconds=-30)
    assert reminders.is_relevant(occurrence) is False


@pytest.mark.req("REQ-018")
def test_linked_reminder_stops_when_task_done(parent_client: Client, family: dict[str, Any]) -> None:
    task = create_item(
        parent_client, type="task", title="Dishes", start_at=later(0.01), assignee_member_ids=[family["maya"].pk]
    )
    root = Occurrence.objects.get(item_id=task["id"])
    reminders.queue_due()
    assert parent_client.post(f"/v1/occurrences/{root.pk}/completions", {}, content_type=JSON).status_code == 201
    handed: list[str] = []
    reminders.dispatch_due(lambda n, d: handed.append(n))
    deliver.send(handed[0])
    assert Notification.objects.get().status == "cancelled"


@pytest.mark.req("REQ-018")
def test_failed_delivery_retries_three_times_then_records(
    parent_client: Client, family: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    reminder_now(parent_client, family["maya"])
    reminders.queue_due()
    row = Notification.objects.get()
    monkeypatch.setattr(
        deliver, "send_email", lambda *a: (_ for _ in ()).throw(DeliveryError("SMTP down", retryable=True))
    )
    delays = [deliver.send(row.pk) for _ in range(4)]
    assert delays[:3] == [30.0, 120.0, 480.0] and delays[3] is None
    row.refresh_from_db()
    assert row.status == "failed" and row.attempt == 4 and row.error == "SMTP down"


@pytest.mark.req("REQ-019")
def test_quiet_hours_hold_non_urgent_reminders(parent_client: Client, family: dict[str, Any]) -> None:
    local = now().astimezone(ZoneInfo("America/Edmonton"))
    start = (local - timedelta(hours=1)).strftime("%H:%M")
    end = (local + timedelta(hours=2)).strftime("%H:%M")
    NotificationPreference.objects.create(user=family["kid"], channels_by_type={}, quiet_start=start, quiet_end=end)
    reminder_now(parent_client, family["maya"])
    reminder_now(parent_client, family["maya"], urgent=True)
    reminders.queue_due()
    statuses = sorted(Notification.objects.values_list("status", flat=True))
    assert statuses == ["held", "queued"]
    held = Notification.objects.get(status="held")
    assert held.send_at.astimezone(local.tzinfo).strftime("%H:%M") == end


@pytest.mark.req("REQ-019")
def test_channel_turned_off_is_not_used(kid_client: Client, parent_client: Client, family: dict[str, Any]) -> None:
    body = {
        "channels_by_type": {"task": [], "event": ["email"], "reminder": []},
        "quiet_start": None,
        "quiet_end": None,
    }
    saved = kid_client.put("/v1/me/notification-preferences", body, content_type=JSON)
    assert saved.status_code == 200 and saved.json()["channels_by_type"]["reminder"] == []
    reminder_now(parent_client, family["maya"])
    reminders.queue_due()
    assert Notification.objects.count() == 0
    sms = kid_client.put(
        "/v1/me/notification-preferences", body | {"channels_by_type": {"task": ["sms"], "event": [], "reminder": []}},
        content_type=JSON,
    )  # fmt: skip
    assert sms.status_code == 422  # SMS is off (REQ-035)


@pytest.mark.req("REQ-033")
@override_settings(**NTFY)
@respx.mock
def test_ntfy_topic_and_publish(kid_client: Client, parent_client: Client, family: dict[str, Any]) -> None:
    created = kid_client.post("/v1/me/ntfy-subscriptions", {"platform": "ntfy_app"}, content_type=JSON)
    assert created.status_code == 201
    topic = created.json()["topic"]
    assert len(topic) == 36 and created.json()["subscribe_url"] == f"https://ntfy.test/{topic}"
    kid_client.put(
        "/v1/me/notification-preferences",
        {"channels_by_type": {"task": ["ntfy"], "event": ["ntfy"], "reminder": ["ntfy"]}}, content_type=JSON,
    )  # fmt: skip
    route = respx.post("http://ntfy.internal").mock(return_value=httpx.Response(200, json={"id": "abc"}))
    reminder_now(parent_client, family["maya"])
    queue_and_send()
    sent = route.calls.last.request
    payload = json.loads(sent.content)
    assert payload["topic"] == topic and payload["title"] == "Water the plants" and "/occurrences/" in payload["click"]
    assert Notification.objects.get().provider_ref == "abc"


@pytest.mark.req("REQ-020")
@override_settings(VAPID_PUBLIC_KEY="pub", VAPID_PRIVATE_KEY="priv")
def test_push_subscription_used_then_deleted_when_gone(
    kid_client: Client, parent_client: Client, family: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    body = {"endpoint": "https://push.test/s/1", "keys": {"p256dh": "BOr", "auth": "k9"}, "expirationTime": None}
    assert kid_client.post("/v1/me/push-subscriptions", body, content_type=JSON).status_code == 201
    assert PushSubscription.objects.get().user == family["kid"]
    kid_client.put(
        "/v1/me/notification-preferences",
        {"channels_by_type": {"task": ["push"], "event": ["push"], "reminder": ["push"]}}, content_type=JSON,
    )  # fmt: skip
    calls: list[str] = []

    def gone(endpoint: str, *args: object) -> str:
        calls.append(endpoint)
        raise webpush.SubscriptionGone("gone")

    monkeypatch.setattr(webpush, "send", gone)
    reminder_now(parent_client, family["maya"])
    queue_and_send()
    assert calls == ["https://push.test/s/1"] and PushSubscription.objects.count() == 0


@pytest.mark.req("REQ-034")
@override_settings(**TELEGRAM)
@respx.mock
def test_telegram_link_and_done(kid_client: Client, parent_client: Client, family: dict[str, Any]) -> None:
    sent = respx.post("http://tg.test/bot123:abc/sendMessage").mock(
        return_value=httpx.Response(200, json={"ok": True, "result": {"message_id": 7}})
    )
    answered = respx.post("http://tg.test/bot123:abc/answerCallbackQuery").mock(
        return_value=httpx.Response(200, json={"ok": True, "result": True})
    )
    link = kid_client.post("/v1/me/telegram-links", {}, content_type=JSON).json()
    code = link["link_url"].split("start=")[1]
    assert link["link_url"].startswith("https://t.me/HaverhillBot?start=") and link["linked"] is False
    telegram_bot.handle_update(
        {"update_id": 1, "message": {"text": f"/start {code}", "chat": {"id": 42}, "from": {"id": 42}}}
    )
    assert kid_client.get("/v1/me").json()["telegram_linked"] is True
    kid_client.put(
        "/v1/me/notification-preferences",
        {"channels_by_type": {"task": ["telegram"], "event": [], "reminder": []}}, content_type=JSON,
    )  # fmt: skip
    task = create_item(
        parent_client, type="task", title="Dishes", start_at=later(0.01), assignee_member_ids=[family["maya"].pk]
    )
    queue_and_send()
    keyboard = json.loads(sent.calls.last.request.content)["reply_markup"]["inline_keyboard"][0]
    assert [b["text"] for b in keyboard] == ["Done", "Snooze 10 min"]
    telegram_bot.handle_update({"update_id": 2, "callback_query": {
        "id": "cb1", "data": keyboard[0]["callback_data"], "from": {"id": 42}, "message": {"chat": {"id": 42}}}})  # fmt: skip
    root = Occurrence.objects.get(item_id=task["id"])
    assert root.status == "done" and root.completed_by == family["kid"]
    assert answered.called


@pytest.mark.req("REQ-034")
@override_settings(**TELEGRAM)
@respx.mock
def test_telegram_link_expires_after_15_minutes(kid_client: Client, family: dict[str, Any]) -> None:
    respx.post("http://tg.test/bot123:abc/sendMessage").mock(
        return_value=httpx.Response(200, json={"ok": True, "result": {}})
    )
    code = kid_client.post("/v1/me/telegram-links", {}, content_type=JSON).json()["link_url"].split("start=")[1]
    set_setting("test_clock_offset_seconds", 16 * 60)
    telegram_bot.handle_update({"update_id": 1, "message": {"text": f"/start {code}", "chat": {"id": 42}, "from": {}}})
    assert telegram_bot.is_linked(family["kid"]) is False


@pytest.mark.req("REQ-035")
def test_sms_provider_setting_applies_without_restart(client: Client, make_user: Any) -> None:
    from notifications.clients import sms

    assert sms.provider().name == "none"
    set_setting("sms_provider", "android_gateway")
    assert sms.provider().name == "android_gateway" and sms.sms_enabled()
    set_setting("sms_provider", "none")
    assert sms.sms_enabled() is False


@pytest.mark.req("REQ-033")
def test_ntfy_off_refuses_topic(kid_client: Client, family: dict[str, Any]) -> None:
    assert kid_client.post("/v1/me/ntfy-subscriptions", {"platform": "ntfy_app"}, content_type=JSON).status_code == 409
    assert NtfySubscription.objects.count() == 0
