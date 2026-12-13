"""Long-poll the Telegram Bot API for Start (linking) and button presses (REQ-034). Runs as its own service."""

import logging
import time
from typing import Any

from django.core.management.base import BaseCommand

from notifications.clients import telegram
from notifications.clients.errors import DeliveryError
from notifications.services.telegram_bot import poll_once

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Receive Telegram updates by long polling (no inbound connection needed)."

    def handle(self, *args: Any, **options: Any) -> None:
        if not telegram.enabled():
            logger.info("TELEGRAM_BOT_TOKEN is not set; Telegram polling is idle")
            while True:
                time.sleep(3600)
        while True:
            try:
                poll_once()
            except DeliveryError as exc:
                logger.warning("Telegram polling failed: %s", exc)
                time.sleep(5)
