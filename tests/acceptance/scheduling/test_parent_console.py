"""Acceptance tests for REQ-037 (SPEC-001): one test per acceptance criterion (web app screens, Playwright)."""

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    browser_page,
    create_account,
    create_member,
    member_account,
    new_client,
    sign_in,
)

SECTIONS = ["Members", "Schedules", "Rewards", "Reports"]


def console_links(base_url: str, account: Account) -> list[str]:
    with new_client(base_url) as c:
        assert sign_in(c, account).status_code == 200
        with browser_page(base_url, c) as page:
            page.goto("/console")
            page.get_by_role("navigation", name="Console").wait_for()
            links: list[str] = page.get_by_role("navigation", name="Console").get_by_role("link").all_inner_texts()
            return links


@pytest.mark.req("REQ-037")
@pytest.mark.spec("SPEC-001")
def test_req037_c1_guardian_opens_console(base_url: str, admin_account: Account) -> None:
    """REQ-037 criterion 1: WHEN a guardian opens the console THE SYSTEM SHALL show Members, Schedules, Rewards and Reports, and hide System."""
    guardian = create_account(base_url, admin_account, "guardian", "dad")
    assert console_links(base_url, guardian) == SECTIONS


@pytest.mark.req("REQ-037")
@pytest.mark.spec("SPEC-001")
def test_req037_c2_admin_opens_console(base_url: str, admin_account: Account) -> None:
    """REQ-037 criterion 2: WHEN an admin opens the console THE SYSTEM SHALL also show System."""
    assert console_links(base_url, admin_account) == [*SECTIONS, "System"]


@pytest.mark.req("REQ-037")
@pytest.mark.spec("SPEC-001")
def test_req037_c3_member_opens_console_address(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-037 criterion 3: WHEN a member opens a console address THE SYSTEM SHALL show their own Today view instead."""
    own = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, own["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        with browser_page(base_url, c) as page:
            for path in ("/console", "/console/members", "/console/system"):
                page.goto(path)
                page.get_by_role("heading", name="Today").wait_for()
                assert page.get_by_role("navigation", name="Console").count() == 0
