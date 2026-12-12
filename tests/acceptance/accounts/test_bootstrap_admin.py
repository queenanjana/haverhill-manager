"""Acceptance tests for REQ-001 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-001")
@pending
def test_req001_c1_operator_runs_create_admin_email_mobile() -> None:
    """REQ-001 criterion 1: WHEN the operator runs `create-admin` with an email or mobile number and no administrator exists THE SYSTEM SHALL create an active administrator account and print a one-time password-setup link."""
    raise NotImplementedError


@pytest.mark.req("REQ-001")
@pending
def test_req001_c2_create_admin_runs_administrator_already_exists() -> None:
    """REQ-001 criterion 2: WHEN `create-admin` runs and an administrator already exists THE SYSTEM SHALL refuse unless `--force` is given."""
    raise NotImplementedError


@pytest.mark.req("REQ-001")
@pending
def test_req001_c3_anyone_requests_account_creation_endpoint_without() -> None:
    """REQ-001 criterion 3: WHEN anyone requests an account-creation endpoint without a valid invitation THE SYSTEM SHALL respond 404."""
    raise NotImplementedError
