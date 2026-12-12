"""Acceptance tests for REQ-031 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-031")
@pending
def test_req031_c1_apk_installed_phone_unifiedpush_distributor_ntfy() -> None:
    """REQ-031 criterion 1: WHEN the APK is installed on a phone with a UnifiedPush distributor (ntfy) and the user signs in THE SYSTEM SHALL register for notifications and show reminders as Android notifications, with no Google services required."""
    raise NotImplementedError


@pytest.mark.req("REQ-031")
@pending
def test_req031_c2_phone_not_home_network_tailnet() -> None:
    """REQ-031 criterion 2: WHEN the phone is not on the home network or tailnet THE SYSTEM SHALL show a clear "not connected" screen."""
    raise NotImplementedError
