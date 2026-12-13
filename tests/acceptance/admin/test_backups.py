"""Acceptance tests for REQ-028 (SPEC-001): one test per acceptance criterion. The nightly job runs on the
worker's minute ticks; the staging clock (test hook) jumps ahead a month."""

# Change history
# 2026-12-13T12:15:00.000Z SPEC-002 (REQ-028): test bug, the app behaves as documented: c1 moved the clock 31 days, past the 30-day session limit (REQ-005), and got 401; now signs in again after the jump, and waits for the
#   nightly backup taken after the jump (one may also run at real time as soon as the backup time is set).
#   Approved by: 223433117+queenanjana@users.noreply.github.com (chat, 2026-12-13T12:09:38.000Z).

import re
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from tests.acceptance.conftest import Account, set_clock, sign_in, stamp, wait_for

pytestmark = pytest.mark.usefixtures("restore_settings")
FILE_NAME = re.compile(r"^backup_\d{17}\.db$")


def backups(c: httpx.Client) -> list[dict[str, Any]]:
    response = c.get("/v1/admin/backups", params={"page_size": "200"})
    assert response.status_code == 200, response.text
    rows: list[dict[str, Any]] = response.json()["data"]
    return rows


def take_backup(c: httpx.Client) -> dict[str, Any]:
    response = c.post("/v1/admin/backups", json={})
    assert response.status_code == 202, response.text
    backup_id = response.json()["id"]
    done: dict[str, Any] = wait_for(
        lambda: [b for b in backups(c) if b["id"] == backup_id and b["status"] == "done"], timeout=60
    )[0]
    return done


@pytest.mark.req("REQ-028")
@pytest.mark.spec("SPEC-001")
def test_req028_c1_nightly_backup_time_arrives(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-028 criterion 1: WHEN the nightly backup time arrives THE SYSTEM SHALL write `backup_<compact UTC>.db` and delete backups older than 30 days."""
    old = take_backup(admin_client)
    assert admin_client.patch("/v1/admin/settings", json={"backup_time": "00:00"}).status_code == 200
    jumped = stamp(datetime.now(UTC) + timedelta(days=31) - timedelta(minutes=5))
    set_clock(base_url, 31 * 24 * 3600)  # a new household day, a month on: the nightly backup is due
    assert sign_in(admin_client, admin_account).status_code == 200  # sessions end after 30 days (REQ-005)

    def nightly_after_jump() -> list[dict[str, Any]]:
        rows = backups(admin_client)
        return [b for b in rows if b["trigger"] == "nightly" and b["status"] == "done" and b["created_at"] >= jumped]

    nightly = wait_for(nightly_after_jump, timeout=150)[0]
    assert FILE_NAME.match(nightly["file_name"])
    assert nightly["file_name"][7:15] == nightly["created_at"][:10].replace("-", "")
    assert old["id"] not in {b["id"] for b in backups(admin_client)}
    gone = admin_client.get(f"/v1/admin/backups/{old['id']}/file")
    assert gone.status_code == 404


@pytest.mark.req("REQ-028")
@pytest.mark.spec("SPEC-001")
def test_req028_c2_administrator_requests_backup(admin_client: httpx.Client) -> None:
    """REQ-028 criterion 2: WHEN an administrator requests a backup THE SYSTEM SHALL respond 202 and list it once written."""
    backup = take_backup(admin_client)
    assert FILE_NAME.match(backup["file_name"]) and backup["size_bytes"] > 0 and backup["trigger"] == "manual"
    download = admin_client.get(f"/v1/admin/backups/{backup['id']}/file")
    assert download.status_code == 200
    assert download.content.startswith(b"SQLite format 3\x00")
    assert len(download.content) == backup["size_bytes"]
