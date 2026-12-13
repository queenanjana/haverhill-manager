"""Acceptance tests for REQ-031 (SPEC-001): one test per acceptance criterion, on an Android emulator or phone
driven through adb (see tests/acceptance/clients/android.py)."""

from datetime import UTC, datetime

import httpx
import pytest

from tests.acceptance.clients import android
from tests.acceptance.conftest import (
    Account,
    create_item,
    create_member,
    emails_to,
    in_hours,
    latest_code,
    member_account,
    new_client,
    save_channels,
    setting,
    sign_in,
    wait_for,
)


@pytest.mark.req("REQ-031")
@pytest.mark.spec("SPEC-001")
def test_req031_c1_apk_installed_phone_unifiedpush_distributor_ntfy(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-031 criterion 1: WHEN the APK is installed on a phone with a UnifiedPush distributor (ntfy) and the user signs in THE SYSTEM SHALL register for notifications and show reminders as Android notifications, with no Google services required."""
    android.require_device()
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    android.build_and_install(base_url, setting("ACCEPTANCE_CA_BUNDLE"))
    android.launch()
    form = android.wait_for_text(r"Sign in", timeout=90)
    android.tap(android.fields(form)[0])
    android.type_text(kid.email)
    android.key(android.TAB)
    android.type_text(kid.password)
    before = len(emails_to(kid.email))
    android.key(android.ENTER)
    code_form = android.wait_for_text(r"code", timeout=60)
    android.tap(android.fields(code_form)[0])
    android.type_text(latest_code(kid.email, before))
    android.key(android.ENTER)

    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200

        def registered() -> list[dict[str, object]]:
            rows = c.get("/v1/me/ntfy-subscriptions").json()["data"]
            return [r for r in rows if r["platform"] == "unifiedpush" and r["endpoint"]]

        wait_for(registered, timeout=120)
        save_channels(c, ["ntfy"])
    title = f"Water the plants {datetime.now(UTC):%H%M%S}"
    create_item(
        admin_client, type="reminder", title=title, start_at=in_hours(70 / 3600), assignee_member_ids=[member["id"]]
    )
    wait_for(lambda: title in android.notifications(), timeout=240)
    packages = android.adb("shell", "dumpsys", "package", android.PACKAGE)
    assert "com.google.android.gms" not in packages and "c2dm" not in packages  # no Google push services used


@pytest.mark.req("REQ-031")
@pytest.mark.spec("SPEC-001")
def test_req031_c2_phone_not_home_network_tailnet() -> None:
    """REQ-031 criterion 2: WHEN the phone is not on the home network or tailnet THE SYSTEM SHALL show a clear "not connected" screen."""
    android.require_device(distributor=False)
    android.build_and_install("https://10.0.2.2:9", None)  # the emulator's host, on a port nothing listens on
    android.launch()
    root = android.wait_for_text(r"^Not connected$", timeout=90)
    assert any("Try again" in t for t in android.texts(root))
    assert any("tailnet" in t for t in android.texts(root))
