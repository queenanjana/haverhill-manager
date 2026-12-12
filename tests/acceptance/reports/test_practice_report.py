"""Acceptance tests for REQ-022 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-022")
@pending
def test_req022_c1_practice_report_requested() -> None:
    """REQ-022 criterion 1: WHEN a practice report is requested THE SYSTEM SHALL return total minutes, target minutes and session count per interval."""
    raise NotImplementedError
