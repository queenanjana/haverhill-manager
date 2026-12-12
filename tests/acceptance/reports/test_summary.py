"""Acceptance tests for REQ-023 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-023")
@pending
def test_req023_c1_summary_requested() -> None:
    """REQ-023 criterion 1: WHEN a summary is requested THE SYSTEM SHALL return per member: due today, done today, current streak and best streak."""
    raise NotImplementedError
