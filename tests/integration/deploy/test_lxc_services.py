"""Acceptance tests for REQ-032 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-032")
@pending
def test_req032_c1_container_boots() -> None:
    """REQ-032 criterion 1: WHEN the container boots THE SYSTEM SHALL start the web and worker services and apply pending migrations."""
    raise NotImplementedError


@pytest.mark.req("REQ-032")
@pending
def test_req032_c2_device_home_network_tailnet_opens_app() -> None:
    """REQ-032 criterion 2: WHEN a device on the home network, or on the tailnet, opens the app's address THE SYSTEM SHALL serve it over HTTPS with a certificate the device trusts."""
    raise NotImplementedError
