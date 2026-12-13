"""Shared fixtures for acceptance tests: black box, through public interfaces only.

REQ-001 to REQ-042 (SPEC-001): the base URL and test accounts come from the environment, never hardcoded.
`scripts/test/staging-up.sh` writes tests/test-runs/staging.env; values already in the environment win.
Interfaces used: the HTTP API, the `haverhill-manage` CLI in the app container (STAGING_APP_EXEC), Mailpit's API
for captured email (MAILPIT_URL), the SMS gateway double in the doubles container (STAGING_DOUBLES_EXEC) and
the staging-only test hooks (clock, throttles).
"""

import json
import os
import random
import re
import shlex
import subprocess
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest

STAGING_ENV = Path(__file__).resolve().parents[1] / "test-runs" / "staging.env"
PASSWORD = "acceptance passphrase " + uuid.uuid4().hex[:8]  # generated per run, never stored


def _load_staging_env() -> None:
    if not STAGING_ENV.is_file():
        return
    for line in STAGING_ENV.read_text("utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip())


_load_staging_env()


def setting(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        pytest.skip(f"{name} is not set (run scripts/test/staging-up.sh)")
    return value


@pytest.fixture(scope="session")
def base_url() -> str:
    return setting("ACCEPTANCE_BASE_URL").rstrip("/")


def verify() -> str | bool:
    return os.environ.get("ACCEPTANCE_CA_BUNDLE") or True


class BrowserClient(httpx.Client):
    """An httpx client that may be used in a `with` block after its first request: httpx 0.29 refuses to enter a
    client that is already open, and `new_client` opens it to fetch the CSRF cookie."""

    def __enter__(self) -> "BrowserClient":
        return self


def new_client(base: str) -> httpx.Client:
    """A browser-like client: cookie jar, Origin header and the CSRF token echoed on unsafe requests."""
    client = BrowserClient(
        base_url=base, verify=verify(), timeout=30.0, headers={"Origin": base, "Referer": base + "/"}
    )

    def add_csrf(request: httpx.Request) -> None:
        token = client.cookies.get("csrftoken")
        if token and request.method not in ("GET", "HEAD"):
            request.headers["X-CSRFToken"] = token

    client.event_hooks = {"request": [add_csrf], "response": []}
    client.get("/v1/health")  # sets the CSRF cookie
    return client


@pytest.fixture
def client(base_url: str) -> Iterator[httpx.Client]:
    with new_client(base_url) as c:
        yield c


@pytest.fixture
def client_factory(base_url: str) -> Iterator[Callable[[], httpx.Client]]:
    made: list[httpx.Client] = []

    def make() -> httpx.Client:
        made.append(new_client(base_url))
        return made[-1]

    yield make
    for c in made:
        c.close()


def _hooks(base: str) -> httpx.Client:
    return httpx.Client(base_url=base, verify=verify(), timeout=30.0)


@pytest.fixture(autouse=True)
def reset_test_hooks() -> Iterator[None]:
    """Each test starts with the real clock and no throttle history (staging-only hooks)."""
    base = os.environ.get("ACCEPTANCE_BASE_URL", "").rstrip("/")
    if not base:
        yield
        return
    with _hooks(base) as hooks:
        hooks.delete("/v1/test-hooks/clock")
        hooks.delete("/v1/test-hooks/throttles")
        yield
        hooks.delete("/v1/test-hooks/clock")
        hooks.delete("/v1/test-hooks/throttles")


def set_clock(base: str, offset_seconds: float) -> None:
    """Shift the staging clock (test hook) by `offset_seconds` from real time."""
    with _hooks(base) as hooks:
        assert hooks.put("/v1/test-hooks/clock", json={"offset_seconds": offset_seconds}).status_code == 200


# --- the app container's command line ---------------------------------------------------------------------------
def run_cli(*args: str, env: dict[str, str] | None = None, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    prefix = shlex.split(setting("STAGING_APP_EXEC"))
    extra = [f"{k}={v}" for k, v in (env or {}).items()]
    command = prefix + (["env", *extra] if extra else []) + list(args)
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout)


def run_in_doubles(*args: str) -> subprocess.CompletedProcess[str]:
    """Run a command in the test-doubles container, whose address is outside ALLOWED_NETWORKS."""
    prefix = shlex.split(setting("STAGING_DOUBLES_EXEC"))
    return subprocess.run(prefix + list(args), capture_output=True, text=True, timeout=120)


def manage(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return run_cli("haverhill-manage", *args, env=env)


# --- email captured by Mailpit -------------------------------------------------------------------------------------
def emails_to(address: str) -> list[dict[str, Any]]:
    with httpx.Client(base_url=setting("MAILPIT_URL"), timeout=15.0) as mailpit:
        found = mailpit.get("/api/v1/search", params={"query": f'to:"{address}"'}).json()
        messages: list[dict[str, Any]] = found.get("messages") or []
        return messages


def latest_email_text(address: str, after: int = 0, wait: float = 20.0) -> str:
    """Text of the newest email to `address`, waiting until more than `after` have arrived."""
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        messages = emails_to(address)
        if len(messages) > after:
            with httpx.Client(base_url=setting("MAILPIT_URL"), timeout=15.0) as mailpit:
                body: dict[str, Any] = mailpit.get(f"/api/v1/message/{messages[0]['ID']}").json()
                return str(body.get("Text", ""))
        time.sleep(0.5)
    raise AssertionError(f"no email to {address} within {wait} s")


def latest_code(address: str, after: int = 0) -> str:
    match = re.search(r"\b(\d{6})\b", latest_email_text(address, after))
    assert match, "no 6-digit code in the email"
    return match.group(1)


def unique_email(label: str) -> str:
    return f"{label}-{uuid.uuid4().hex[:10]}@acceptance.test"


# --- text messages captured by the SMS gateway double ------------------------------------------------------------
def sms_to(number: str) -> list[dict[str, str]]:
    result = run_in_doubles(
        "curl", "-fsS", "--get", "--data-urlencode", f"to={number}", "http://127.0.0.1:8030/messages"
    )
    assert result.returncode == 0, result.stderr
    messages: list[dict[str, str]] = json.loads(result.stdout)["messages"]
    return messages


def latest_sms_text(number: str, after: int = 0, wait: float = 20.0) -> str:
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        messages = sms_to(number)
        if len(messages) > after:
            return messages[0]["message"]
        time.sleep(0.5)
    raise AssertionError(f"no text message to {number} within {wait} s")


def unique_phone() -> str:
    """A random Alberta-style mobile number in E.164 form; it only ever reaches the SMS double."""
    return f"+1780{random.randint(2_000_000, 9_999_999)}"  # noqa: S311  # not security sensitive


# --- accounts ------------------------------------------------------------------------------------------------------
@dataclass
class Account:
    email: str
    password: str
    user_id: str


def setup_link_token(output: str) -> str:
    match = re.search(r"/invite/([A-Za-z0-9_-]+)", output)
    assert match, f"no setup link in: {output}"
    return match.group(1)


def invite(c: httpx.Client, role: str, label: str, display_name: str = "") -> tuple[str, str, dict[str, Any]]:
    """As a signed-in administrator, invite a new email address; returns (email, link token, invitation)."""
    email = unique_email(label)
    response = c.post(
        "/v1/invitations",
        json={"channel": "email", "destination": email, "role": role, "display_name": display_name or label.title()},
    )
    assert response.status_code == 201, response.text
    return email, setup_link_token(latest_email_text(email)), response.json()


def accept(base: str, token: str, email: str) -> Account:
    """Accept an invitation link with a password and the emailed code."""
    with new_client(base) as c:
        before = len(emails_to(email))
        started = c.post(f"/v1/invitation-tokens/{token}/acceptances", json={"password": PASSWORD})
        assert started.status_code == 202, started.text
        done = c.post(
            "/v1/auth/mfa-verifications",
            json={"challenge_id": started.json()["challenge_id"], "code": latest_code(email, before)},
        )
        assert done.status_code == 200, done.text
        return Account(email=email, password=PASSWORD, user_id=done.json()["user"]["id"])


def create_account(base: str, admin: "Account", role: str, label: str) -> Account:
    """A new active user with the given role, invited by `admin` and accepted."""
    with new_client(base) as c:
        assert sign_in(c, admin).status_code == 200
        email, token, _ = invite(c, role, label)
    return accept(base, token, email)


def create_admin_account(base: str, label: str = "admin") -> Account:
    """A fresh administrator via `create-admin --force` and its password-setup link."""
    email = unique_email(label)
    result = manage("create-admin", "--email", email, "--display-name", label.title(), "--force")
    assert result.returncode == 0, result.stderr
    token = setup_link_token(result.stdout)
    with new_client(base) as c:
        before = len(emails_to(email))
        started = c.post(f"/v1/invitation-tokens/{token}/acceptances", json={"password": PASSWORD})
        assert started.status_code == 202, started.text
        done = c.post(
            "/v1/auth/mfa-verifications",
            json={"challenge_id": started.json()["challenge_id"], "code": latest_code(email, before)},
        )
        assert done.status_code == 200, done.text
        return Account(email=email, password=PASSWORD, user_id=done.json()["user"]["id"])


@pytest.fixture
def admin_account(base_url: str) -> Account:
    return create_admin_account(base_url)


def start_sign_in(c: httpx.Client, account: Account) -> httpx.Response:
    return c.post("/v1/auth/sessions", json={"identifier": account.email, "password": account.password})


def sign_in(c: httpx.Client, account: Account, trust_device: bool = False) -> httpx.Response:
    """Full sign-in: password, then the emailed code. Returns the final response (200 when signed in)."""
    before = len(emails_to(account.email))
    started = start_sign_in(c, account)
    if started.status_code == 200:
        return started
    assert started.status_code == 202, started.text
    return c.post(
        "/v1/auth/mfa-verifications",
        json={
            "challenge_id": started.json()["challenge_id"],
            "code": latest_code(account.email, before),
            "trust_device": trust_device,
        },
    )


# --- family members, items and the agenda (REQ-011 onward) ---------------------------------------------------------
def stamp(at: datetime) -> str:
    return at.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def in_hours(hours: float) -> str:
    """A UTC timestamp `hours` from now (real time; tests that move the clock say so)."""
    return stamp(datetime.now(UTC) + timedelta(hours=hours))


def create_member(c: httpx.Client, name: str, colour: str = "#7C3AED") -> dict[str, Any]:
    response = c.post("/v1/members", json={"display_name": f"{name} {uuid.uuid4().hex[:6]}", "colour": colour})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def member_account(base: str, admin: Account, member_id: str, label: str = "kid") -> Account:
    """A `member` sign-in linked to an existing member profile."""
    with new_client(base) as c:
        assert sign_in(c, admin).status_code == 200
        email = unique_email(label)
        response = c.post(
            "/v1/invitations",
            json={"channel": "email", "destination": email, "role": "member", "member_id": member_id},
        )
        assert response.status_code == 201, response.text
        token = setup_link_token(latest_email_text(email))
    return accept(base, token, email)


def create_item(c: httpx.Client, **fields: Any) -> dict[str, Any]:
    response = c.post("/v1/items", json=fields)
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def agenda(
    c: httpx.Client, hours_back: float = 48, hours_ahead: float = 24 * 7, **filters: str
) -> list[dict[str, Any]]:
    params = {"from": in_hours(-hours_back), "to": in_hours(hours_ahead)} | filters
    response = c.get("/v1/occurrences", params=params)
    assert response.status_code == 200, response.text
    rows: list[dict[str, Any]] = response.json()["data"]
    return rows


def of_item(rows: list[dict[str, Any]], item_id: str) -> list[dict[str, Any]]:
    return [row for row in rows if row["item"]["id"] == item_id]


@pytest.fixture
def admin_client(base_url: str, admin_account: Account) -> Iterator[httpx.Client]:
    with new_client(base_url) as c:
        assert sign_in(c, admin_account).status_code == 200
        yield c


# --- screens (Playwright) ----------------------------------------------------------------------------------------
@contextmanager
def browser_page(base: str, c: httpx.Client) -> Iterator[Any]:
    """A Chromium page carrying the session of the signed-in client `c`. Staging uses its own internal CA, which
    the bundled browser cannot load, so certificate errors are ignored for staging only."""
    from playwright._impl._api_structures import SetCookieParam
    from playwright.sync_api import sync_playwright

    host = httpx.URL(base).host
    cookies: list[SetCookieParam] = [{"name": k, "value": v, "domain": host, "path": "/"} for k, v in c.cookies.items()]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(base_url=base, ignore_https_errors=True)
        context.add_cookies(cookies)
        try:
            yield context.new_page()
        finally:
            browser.close()


@contextmanager
def household_zone(base: str, zone: str) -> Iterator[None]:
    """Use a household time zone with daylight saving for one test (staging hook), then restore the default."""
    with _hooks(base) as hooks:
        assert hooks.put("/v1/test-hooks/household-timezone", json={"timezone": zone}).status_code == 204
        try:
            yield
        finally:
            hooks.delete("/v1/test-hooks/household-timezone")


# --- reminder channels (REQ-018 onward): doubles and the ntfy server ----------------------------------------------
def wait_for(check: Callable[[], Any], timeout: float = 150.0, every: float = 2.0) -> Any:
    """Poll `check` until it returns something truthy; reminders go out on the worker's minute ticks."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        found = check()
        if found:
            return found
        time.sleep(every)
    raise AssertionError(f"nothing within {timeout} s")


def _doubles_json(path: str, **query: str) -> dict[str, Any]:
    args = ["curl", "-fsS", "--get"]
    for key, value in query.items():
        args += ["--data-urlencode", f"{key}={value}"]
    result = run_in_doubles(*args, f"http://127.0.0.1:8031{path}")
    assert result.returncode == 0, result.stderr
    body: dict[str, Any] = json.loads(result.stdout)
    return body


def telegram_messages(chat_id: int) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = _doubles_json("/test/telegram/messages", chat_id=str(chat_id))["messages"]
    return messages


def telegram_failed(chat_id: int) -> list[dict[str, Any]]:
    """Messages the double refused (it always fails chats below 0)."""
    messages: list[dict[str, Any]] = _doubles_json("/test/telegram/failed", chat_id=str(chat_id))["messages"]
    return messages


def link_telegram(c: httpx.Client, chat_id: int) -> None:
    """As the signed-in user `c`, link Telegram to `chat_id` by pressing Start in the double."""
    link = c.post("/v1/me/telegram-links", json={})
    assert link.status_code == 201, link.text
    code = link.json()["link_url"].split("start=", 1)[1]
    telegram_update({"message": {"message_id": 1, "text": f"/start {code}", "chat": {"id": chat_id, "type": "private"},
                                 "from": {"id": chat_id, "is_bot": False, "first_name": "Maya"}}})  # fmt: skip
    wait_for(lambda: c.get("/v1/me").json()["telegram_linked"], timeout=60)


def telegram_answers() -> list[dict[str, Any]]:
    answers: list[dict[str, Any]] = _doubles_json("/test/telegram/answers")["answers"]
    return answers


def telegram_update(update: dict[str, Any]) -> None:
    """A Telegram user doing something (pressing Start or a button), delivered to the bot by the double."""
    result = run_in_doubles(
        "curl", "-fsS", "-X", "POST", "-H", "Content-Type: application/json", "--data", json.dumps(update),
        "http://127.0.0.1:8031/test/telegram/updates",
    )  # fmt: skip
    assert result.returncode == 0, result.stderr


def pushes_to(name: str) -> list[dict[str, Any]]:
    pushes: list[dict[str, Any]] = _doubles_json("/test/push", name=name)["pushes"]
    return pushes


def ntfy_messages(subscribe_url: str) -> list[dict[str, Any]]:
    """Messages cached on a topic, read the way a phone would (anyone who knows the topic may read it)."""
    with httpx.Client(verify=verify(), timeout=15.0) as c:
        response = c.get(f"{subscribe_url}/json", params={"poll": "1", "since": "all"})
    assert response.status_code == 200, response.text
    return [json.loads(line) for line in response.text.splitlines() if line.strip()]


def save_channels(c: httpx.Client, reminder: list[str], **quiet: str | None) -> None:
    body = {"channels_by_type": {"task": reminder, "event": reminder, "reminder": reminder}} | quiet
    response = c.put("/v1/me/notification-preferences", json=body)
    assert response.status_code == 200, response.text


def emails_after(address: str, since: datetime) -> list[dict[str, Any]]:
    return [m for m in emails_to(address) if datetime.fromisoformat(m["Created"].replace("Z", "+00:00")) >= since]


# --- reports (REQ-021 onward): household-local days ---------------------------------------------------------------
HOUSEHOLD_ZONE = "America/Edmonton"  # the staging default; tests that change it restore it


def local_day(days_ago: int) -> str:
    """The household-local calendar date `days_ago` days back, as YYYY-MM-DD."""
    from zoneinfo import ZoneInfo

    return (datetime.now(ZoneInfo(HOUSEHOLD_ZONE)) - timedelta(days=days_ago)).date().isoformat()


def local_noon(days_ago: int) -> str:
    """12:00 household time `days_ago` days back, as a UTC stamp."""
    from zoneinfo import ZoneInfo

    day = datetime.fromisoformat(local_day(days_ago)).replace(hour=12, tzinfo=ZoneInfo(HOUSEHOLD_ZONE))
    return stamp(day)


def past_task(c: httpx.Client, member_id: str, days_ago: int, title: str = "Dishes", **fields: Any) -> dict[str, Any]:
    """A one-off task at noon `days_ago` days back, and its occurrence."""
    item = create_item(
        c, type="task", title=title, start_at=local_noon(days_ago), assignee_member_ids=[member_id], **fields
    )
    rows = agenda(c, hours_back=24 * (days_ago + 2), hours_ahead=24, item_id=item["id"])  # noon today may be ahead
    return of_item(rows, item["id"])[0]


def complete(c: httpx.Client, occurrence: dict[str, Any], **body: Any) -> None:
    """Done at the occurrence's own time (back-dated), so it counts as on time."""
    response = c.post(
        f"/v1/occurrences/{occurrence['id']}/completions", json={"completed_at": occurrence["scheduled_at"]} | body
    )
    assert response.status_code == 201, response.text


# --- administrator pages (REQ-025 onward) ------------------------------------------------------------------------
RESTORED_SETTINGS = ("household_timezone", "sms_provider", "backup_time")


@pytest.fixture
def restore_settings(admin_client: httpx.Client) -> Iterator[dict[str, Any]]:
    """Put the household settings a test changes back the way they were."""
    before: dict[str, Any] = admin_client.get("/v1/admin/settings").json()
    yield before
    response = admin_client.patch("/v1/admin/settings", json={key: before[key] for key in RESTORED_SETTINGS})
    assert response.status_code == 200, response.text


def audit(c: httpx.Client, **filters: str) -> list[dict[str, Any]]:
    response = c.get("/v1/admin/audit-events", params={"page_size": "200"} | filters)
    assert response.status_code == 200, response.text
    rows: list[dict[str, Any]] = response.json()["data"]
    return rows
