"""Acceptance tests for REQ-008 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-008")
@pending
def test_req008_c1_request_arrives_address_outside_allowed_networks() -> None:
    """REQ-008 criterion 1: WHEN a request arrives from an address outside `ALLOWED_NETWORKS` THE SYSTEM SHALL respond 403 without processing it."""
    raise NotImplementedError


@pytest.mark.req("REQ-008")
@pending
def test_req008_c2_server_starts_without_allowed_networks_set() -> None:
    """REQ-008 criterion 2: WHEN the server starts without `ALLOWED_NETWORKS` set THE SYSTEM SHALL refuse to start."""
    raise NotImplementedError
