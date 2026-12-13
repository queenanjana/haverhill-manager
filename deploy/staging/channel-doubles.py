#!/usr/bin/env python3
"""Staging doubles for Telegram and browser push (never used in production). Messages live in memory only.

Telegram Bot API, as the app calls it: POST /bot<token>/getUpdates (long poll), /sendMessage,
/answerCallbackQuery. Test controls: POST /test/telegram/updates queues an update (a user pressing Start or a
button); GET /test/telegram/messages?chat_id= and GET /test/telegram/answers list what the bot sent. sendMessage to
a chat id below 0 always fails with 502 (for the retry test); GET /test/telegram/failed?chat_id= lists those tries.
Web push: POST /push/<name> accepts a push (410 when <name> starts with "gone-"); GET /test/push?name= lists them.
"""

import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN = os.environ.get("TELEGRAM_DOUBLE_TOKEN", "")
COND = threading.Condition()
UPDATES: list[dict[str, object]] = []
MESSAGES: list[dict[str, object]] = []
ANSWERS: list[dict[str, object]] = []
FAILED: list[dict[str, object]] = []
PUSHES: list[dict[str, object]] = []
STATE = {"next_update": 1, "next_message": 1}


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: object) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self) -> bytes:
        return self.rfile.read(int(self.headers.get("Content-Length", "0")))

    def _json(self) -> dict[str, object]:
        raw = self._body()
        value = json.loads(raw or b"{}")
        return value if isinstance(value, dict) else {}

    def _bot(self, method: str) -> None:
        payload = self._json()
        if method == "getUpdates":
            offset = int(str(payload.get("offset") or 0))
            deadline = time.monotonic() + min(float(str(payload.get("timeout") or 0)), 25.0)
            with COND:
                while True:
                    found = [u for u in UPDATES if int(str(u["update_id"])) >= offset]
                    remaining = deadline - time.monotonic()
                    if found or remaining <= 0:
                        break
                    COND.wait(remaining)
            self._send(200, {"ok": True, "result": found})
        elif method == "sendMessage" and int(str(payload.get("chat_id") or 0)) < 0:
            with COND:
                FAILED.insert(0, payload)
            self._send(502, {"ok": False, "description": "Bad Gateway (staging double: chats below 0 always fail)"})
        elif method == "sendMessage":
            with COND:
                record = dict(payload, message_id=STATE["next_message"])
                STATE["next_message"] += 1
                MESSAGES.insert(0, record)
            self._send(200, {"ok": True, "result": {"message_id": record["message_id"]}})
        elif method == "answerCallbackQuery":
            with COND:
                ANSWERS.insert(0, payload)
            self._send(200, {"ok": True, "result": True})
        else:
            self._send(404, {"ok": False, "description": "Not Found"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path.startswith("/bot"):
            token, _, method = path.removeprefix("/bot").partition("/")
            if TOKEN and token != TOKEN:
                self._send(401, {"ok": False, "description": "Unauthorized"})
                return
            self._bot(method)
        elif path == "/test/telegram/updates":
            update = self._json()
            with COND:
                update["update_id"] = STATE["next_update"]
                STATE["next_update"] += 1
                UPDATES.append(update)
                COND.notify_all()
            self._send(201, update)
        elif path.startswith("/push/"):
            name = path.removeprefix("/push/")
            record = {"name": name, "bytes": len(self._body()), "encoding": self.headers.get("Content-Encoding", ""),
                      "has_vapid": self.headers.get("Authorization", "").startswith("vapid ")}  # fmt: skip
            with COND:
                PUSHES.insert(0, record)
            self._send(410 if name.startswith("gone-") else 201, {})
        else:
            self._send(404, {"error": "not found"})

    def do_GET(self) -> None:
        url = urlparse(self.path)
        query = parse_qs(url.query)
        with COND:
            if url.path == "/test/telegram/messages":
                chat = query.get("chat_id", [""])[0]
                self._send(200, {"messages": [m for m in MESSAGES if not chat or str(m.get("chat_id")) == chat]})
            elif url.path == "/test/telegram/failed":
                chat = query.get("chat_id", [""])[0]
                self._send(200, {"messages": [m for m in FAILED if not chat or str(m.get("chat_id")) == chat]})
            elif url.path == "/test/telegram/answers":
                self._send(200, {"answers": ANSWERS})
            elif url.path == "/test/push":
                name = query.get("name", [""])[0]
                self._send(200, {"pushes": [p for p in PUSHES if not name or p["name"] == name]})
            else:
                self._send(404, {"error": "not found"})

    def log_message(self, format: str, *args: object) -> None:
        return


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8031), Handler).serve_forever()  # noqa: S104  # staging container only
