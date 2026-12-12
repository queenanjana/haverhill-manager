"""Acceptance tests for REQ-017 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-017")
@pending
def test_req017_c1_practice_task_occurrence_completed_practice_minutes() -> None:
    """REQ-017 criterion 1: WHEN a practice task occurrence is completed with `practice_minutes` THE SYSTEM SHALL store the minutes against the member and instrument."""
    raise NotImplementedError


@pytest.mark.req("REQ-017")
@pending
def test_req017_c2_logs_unscheduled_practice_session() -> None:
    """REQ-017 criterion 2: WHEN a user logs an unscheduled practice session THE SYSTEM SHALL store it and include it in practice reports."""
    raise NotImplementedError
