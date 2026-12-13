"""Acceptance tests for REQ-035 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(
    reason="SPEC-001 not implemented (the provider is changed through the admin settings, SPEC-001-PHASE-08)"
)


@pytest.mark.req("REQ-035")
@pending
def test_req035_c1_sms_provider_none() -> None:
    """REQ-035 criterion 1: WHEN the SMS provider is `none` THE SYSTEM SHALL hide SMS everywhere and refuse SMS invitations with 422."""
    raise NotImplementedError


@pytest.mark.req("REQ-035")
@pending
def test_req035_c2_provider_changed() -> None:
    """REQ-035 criterion 2: WHEN the provider is changed THE SYSTEM SHALL use the new provider for the next message without a restart."""
    raise NotImplementedError
