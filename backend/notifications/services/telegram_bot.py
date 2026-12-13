"""Telegram linking and buttons (REQ-034): one-time start links (15 minutes), Done and Snooze 10 min."""

import hashlib
import logging
import secrets
from datetime import timedelta
from typing import Any

from django.db import transaction
from scheduling.services import occurrences
from scheduling.services.access import find_occurrence

from accounts.models import User
from core.clock import now
from core.problems import ProblemError
from core.settings_service import get_setting, set_setting
from core.timefmt import utc_stamp
from notifications.clients import telegram
from notifications.clients.errors import DeliveryError
from notifications.models import Notification, TelegramLink

logger = logging.getLogger(__name__)
LINK_LIFETIME = timedelta(minutes=15)
SNOOZE = timedelta(minutes=10)
OFFSET_KEY = "telegram_update_offset"


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def start_linking(user: User) -> dict[str, Any]:
    if not telegram.enabled():
        raise ProblemError(409, "Telegram is not set up on this server.", slug="channel-off", title="Channel off")
    code = secrets.token_urlsafe(24)
    expires = now() + LINK_LIFETIME
    TelegramLink.objects.update_or_create(
        user=user, defaults={"link_code_hash": _hash(code), "link_expires_at": expires}
    )
    linked = TelegramLink.objects.filter(user=user, chat_id__isnull=False).exists()
    return {"link_url": telegram.start_link(code), "expires_at": utc_stamp(expires), "linked": linked}


def unlink(user: User) -> None:
    TelegramLink.objects.filter(user=user).delete()


def is_linked(user: User) -> bool:
    return TelegramLink.objects.filter(user=user, chat_id__isnull=False).exists()


def _reply(chat_id: int, text: str) -> None:
    try:
        telegram.send_message(chat_id, text)
    except DeliveryError as exc:
        logger.warning("Telegram reply failed: %s", exc)


@transaction.atomic
def _handle_start(chat: dict[str, Any], sender: dict[str, Any], code: str) -> None:
    chat_id = int(chat["id"])
    link = TelegramLink.objects.select_for_update().filter(link_code_hash=_hash(code)).first()
    if link is None or link.link_expires_at is None or link.link_expires_at < now():
        transaction.on_commit(lambda: _reply(chat_id, "That link has expired. Start again from the app."))
        return
    TelegramLink.objects.filter(chat_id=chat_id).exclude(pk=link.pk).delete()  # one account per chat
    link.chat_id = chat_id
    link.username = str(sender.get("username") or "")[:64] or None
    link.link_code_hash = link.link_expires_at = None
    link.linked_at = now()
    link.save()
    transaction.on_commit(lambda: _reply(chat_id, "Linked. Reminders will arrive here."))


def _press(user: User, action: str, occurrence_id: str) -> str:
    occurrence = find_occurrence(user, occurrence_id)  # 404 if this user may not see it, like the app
    root = occurrence
    while root.parent_occurrence is not None:
        root = root.parent_occurrence
    if action == "snooze":
        Notification.objects.create(
            occurrence=occurrence, user=user, channel="telegram", send_at=now() + SNOOZE, status="queued",
            repeat=1000 + Notification.objects.filter(occurrence=occurrence, user=user, repeat__gte=1000).count(),
        )  # fmt: skip
        return "Snoozed for 10 minutes."
    if root.item.type == "task":
        occurrences.complete(user, root, {})
        return f"Done: {root.item.title}"
    if occurrence.item.type == "reminder" and occurrence.status == "pending":
        occurrences.acknowledge(occurrence)
    return "Got it."


def _handle_callback(callback: dict[str, Any]) -> None:
    chat_id = int((callback.get("message") or {}).get("chat", {}).get("id", 0)) or int(callback["from"]["id"])
    link = TelegramLink.objects.select_related("user").filter(chat_id=chat_id).first()
    action, _, occurrence_id = str(callback.get("data", "")).partition(":")
    if link is None or link.user.status != "active" or action not in ("done", "snooze"):
        answer = "This chat is not linked to an account."
    else:
        try:
            answer = _press(link.user, action, occurrence_id)
        except ProblemError as exc:
            answer = str(exc.detail)
    try:
        telegram.answer_callback(str(callback["id"]), answer)
    except DeliveryError as exc:
        logger.warning("Telegram callback answer failed: %s", exc)


def handle_update(update: dict[str, Any]) -> None:
    message = update.get("message")
    if isinstance(message, dict):
        text = str(message.get("text", ""))
        if text.startswith("/start "):
            _handle_start(message.get("chat", {}), message.get("from", {}), text.removeprefix("/start ").strip())
        return
    callback = update.get("callback_query")
    if isinstance(callback, dict):
        _handle_callback(callback)


def poll_once() -> int:
    offset = get_setting(OFFSET_KEY)
    updates = telegram.get_updates(int(offset) if offset is not None else None)
    for update in updates:
        try:
            handle_update(update)
        except Exception:
            logger.exception("Telegram update %s failed", update.get("update_id"))
        set_setting(OFFSET_KEY, int(update.get("update_id", 0)) + 1)
    return len(updates)
