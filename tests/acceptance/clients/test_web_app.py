"""Acceptance tests for REQ-030 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-030")
@pending
def test_req030_c1_app_opened_widths_360_px_1920() -> None:
    """REQ-030 criterion 1: WHEN the app is opened at widths from 360 px to 1920 px THE SYSTEM SHALL show every screen without horizontal scrolling."""
    raise NotImplementedError


@pytest.mark.req("REQ-030")
@pending
def test_req030_c2_supported_browser_visits_over_https() -> None:
    """REQ-030 criterion 2: WHEN a supported browser visits over HTTPS THE SYSTEM SHALL offer installation and show cached screens while offline, read-only."""
    raise NotImplementedError
