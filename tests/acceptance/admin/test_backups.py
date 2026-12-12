"""Acceptance tests for REQ-028 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-028")
@pending
def test_req028_c1_nightly_backup_time_arrives() -> None:
    """REQ-028 criterion 1: WHEN the nightly backup time arrives THE SYSTEM SHALL write `backup_<compact UTC>.db` and delete backups older than 30 days."""
    raise NotImplementedError


@pytest.mark.req("REQ-028")
@pending
def test_req028_c2_administrator_requests_backup() -> None:
    """REQ-028 criterion 2: WHEN an administrator requests a backup THE SYSTEM SHALL respond 202 and list it once written."""
    raise NotImplementedError
