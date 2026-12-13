"""Acceptance tests for REQ-030 (SPEC-001): one test per acceptance criterion, in Chromium (Playwright)."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import httpx
import pytest

from tests.acceptance.conftest import Account, create_item, create_member, in_hours, new_client, sign_in

WIDTHS = (360, 412, 768, 1024, 1280, 1920)
SCREENS = (
    "/", "/calendar", "/practice", "/dashboard", "/reports", "/add", "/account", "/account/notifications",
    "/console/members", "/console/schedules", "/console/reports", "/console/system", "/console/system/users",
    "/console/system/settings", "/console/system/audit", "/console/system/deliveries", "/console/system/backups",
)  # fmt: skip


@contextmanager
def chromium(base: str, c: httpx.Client | None, width: int = 1280) -> Iterator[Any]:
    """A browser context with the session of `c`. Staging's internal CA is not in the bundled browser's store, so
    certificate errors are ignored for staging only (service workers need the switch as well)."""
    from playwright._impl._api_structures import SetCookieParam
    from playwright.sync_api import sync_playwright

    host = httpx.URL(base).host
    cookies: list[SetCookieParam] = (
        [{"name": k, "value": v, "domain": host, "path": "/"} for k, v in c.cookies.items()] if c else []
    )
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--ignore-certificate-errors"])
        context = browser.new_context(base_url=base, ignore_https_errors=True, viewport={"width": width, "height": 800})
        context.add_cookies(cookies)
        try:
            yield context
        finally:
            browser.close()


def overflow(page: Any) -> int:
    """How far the page is wider than the window (0 when nothing scrolls sideways)."""
    width: int = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    return width


@pytest.mark.req("REQ-030")
@pytest.mark.spec("SPEC-001")
def test_req030_c1_app_opened_widths_360_px_1920(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-030 criterion 1: WHEN the app is opened at widths from 360 px to 1920 px THE SYSTEM SHALL show every screen without horizontal scrolling."""
    member = create_member(admin_client, "Maya")
    item = create_item(admin_client, type="task", title="Practise the long piano piece before supper",
                       start_at=in_hours(1), assignee_member_ids=[member["id"]])  # fmt: skip
    screens = (*SCREENS, f"/items/{item['id']}")
    problems = []
    with chromium(base_url, admin_client) as context:
        page = context.new_page()
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 800})
            for path in screens:
                page.goto(path)
                page.wait_for_selector("h1")
                page.wait_for_load_state("networkidle")
                extra = overflow(page)
                if extra > 0:
                    problems.append(f"{path} at {width} px is {extra} px too wide")
    with chromium(base_url, None) as context:
        page = context.new_page()
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 800})
            page.goto("/sign-in")
            page.wait_for_selector("h1")
            if overflow(page) > 0:
                problems.append(f"/sign-in at {width} px is too wide")
    assert problems == []


@pytest.mark.req("REQ-030")
@pytest.mark.spec("SPEC-001")
def test_req030_c2_supported_browser_visits_over_https(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-030 criterion 2: WHEN a supported browser visits over HTTPS THE SYSTEM SHALL offer installation and show cached screens while offline, read-only."""
    manifest = admin_client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    assert "manifest+json" in manifest.headers["Content-Type"]
    body = manifest.json()
    assert body["display"] == "standalone" and body["start_url"] == "/" and body["name"] == "Haverhill"
    sizes = {icon["sizes"] for icon in body["icons"]}
    assert {"192x192", "512x512"} <= sizes
    for icon in body["icons"]:
        assert admin_client.get(icon["src"]).headers["Content-Type"] == "image/png"

    member = create_member(admin_client, "Sam")
    create_item(
        admin_client, type="task", title="Feed the fish", start_at=in_hours(1), assignee_member_ids=[member["id"]]
    )
    with new_client(base_url) as c:
        assert sign_in(c, admin_account).status_code == 200
        with chromium(base_url, c) as context:
            page = context.new_page()
            page.goto("/")
            assert page.evaluate("window.isSecureContext") is True
            assert page.locator('link[rel="manifest"]').count() == 1
            page.evaluate("navigator.serviceWorker.ready.then(() => true)")  # installable: manifest and worker
            page.reload()
            assert page.evaluate("navigator.serviceWorker.controller !== null") is True
            page.goto("/calendar")
            page.wait_for_selector("text=Feed the fish", timeout=20_000)
            page.goto("/dashboard")
            page.wait_for_selector("h1")

            context.set_offline(True)
            page.goto("/calendar")  # a screen opened before: the last copy, from the cache
            page.wait_for_selector("text=Feed the fish", timeout=20_000)
            assert page.get_by_role("status").filter(has_text="You are offline").count() == 1
            write = page.evaluate(
                "fetch('/v1/members', {method: 'POST', headers: {'Content-Type': 'application/json'},"
                " body: '{}'}).then(r => r.status, () => 'failed')"
            )
            assert write == "failed"  # read-only: nothing is queued for later
            context.set_offline(False)
