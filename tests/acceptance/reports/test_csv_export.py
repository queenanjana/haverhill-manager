"""Acceptance tests for REQ-024 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-024")
@pending
def test_req024_c1_report_requested_format_csv() -> None:
    """REQ-024 criterion 1: WHEN a report is requested with `format=csv` THE SYSTEM SHALL return `text/csv` with a header row and the same data as the JSON report."""
    raise NotImplementedError
