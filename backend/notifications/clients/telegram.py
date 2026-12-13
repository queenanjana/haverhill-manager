"""Telegram Bot API (REQ-034): send reminders with Done and Snooze buttons and long-poll for updates.

The bot never needs inbound traffic: `get_updates` long-polls the Bot API.
"""

from typing import Any

import httpx
from django.conf import settings

from notifications.clients.errors import DeliveryError
from notifications.clients.http import post

POLL_SECONDS = 25


def enabled() -> bool:
    return bool(settings.TELEGRAM_BOT_TOKEN)


def _url(method: str) -> str:
    return f"{settings.TELEGRAM_API_BASE}/bot{settings.TELEGRAM_BOT_TOKEN}/{method}"


def _call(method: str, payload: dict[str, Any], attempts: int = 1, read_timeout: float = 10.0) -> Any:
    response = post(
        _url(method), "Telegram", attempts=attempts, answer_last=True, json=payload,
        timeout=httpx.Timeout(read_timeout, connect=5.0),
    )  # fmt: skip
    try:
        body = response.json()
    except ValueError as exc:
        raise DeliveryError(f"Telegram answered HTTP {response.status_code} without JSON", retryable=True) from exc
    if not isinstance(body, dict) or not body.get("ok"):
        description = body.get("description", "") if isinstance(body, dict) else ""
        raise DeliveryError(
            f"Telegram refused {method}: {description or response.status_code}", retryable=response.status_code >= 500
        )
    return body.get("result")


def start_link(code: str) -> str:
    return f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start={code}"


def send_message(chat_id: int, text: str, buttons: list[tuple[str, str]] | None = None) -> str:
    payload: dict[str, Any] = {"chat_id": chat_id, "text": text}
    if buttons:
        payload["reply_markup"] = {
            "inline_keyboard": [[{"text": label, "callback_data": data} for label, data in buttons]]
        }
    result = _call("sendMessage", payload)
    return str(result.get("message_id", "")) if isinstance(result, dict) else ""


def answer_callback(callback_id: str, text: str) -> None:
    _call("answerCallbackQuery", {"callback_query_id": callback_id, "text": text})


def get_updates(offset: int | None) -> list[dict[str, Any]]:
    payload: dict[str, Any] = {"timeout": POLL_SECONDS, "allowed_updates": ["message", "callback_query"]}
    if offset is not None:
        payload["offset"] = offset
    result = _call("getUpdates", payload, read_timeout=POLL_SECONDS + 10)
    return [u for u in result if isinstance(u, dict)] if isinstance(result, list) else []
