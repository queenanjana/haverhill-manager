#!/usr/bin/env python3
"""Staging SMS double (never used in production): speaks the Android SMS gateway API the app uses.

POST /messages {"to": "+1...", "message": "..."} with a Bearer token records the text; GET /messages?to=+1...
lists what was "sent" to that number, newest first. Messages live in memory only.
"""

import json
import os
import threading
import uuid
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN = os.environ.get("SMS_CAPTURE_TOKEN", "")
MESSAGES: list[dict[str, str]] = []
LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: object) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/messages":
            self._send(404, {"error": "not found"})
            return
        if TOKEN and self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self._send(401, {"error": "bad token"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length) or b"{}")
        stamp = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        record = {"id": str(uuid.uuid4()), "to": str(payload.get("to", "")), "message": str(payload.get("message", ""))}
        record["received_at"] = stamp
        with LOCK:
            MESSAGES.insert(0, record)
        self._send(201, {"id": record["id"]})

    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path != "/messages":
            self._send(404, {"error": "not found"})
            return
        to = parse_qs(url.query).get("to", [""])[0]
        with LOCK:
            found = [m for m in MESSAGES if not to or m["to"] == to]
        self._send(200, {"messages": found})

    def log_message(self, format: str, *args: object) -> None:
        return


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8030), Handler).serve_forever()  # noqa: S104  # staging double
