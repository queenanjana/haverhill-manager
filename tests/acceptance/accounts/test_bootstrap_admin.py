"""Acceptance tests for REQ-001 (SPEC-001): one test per acceptance criterion, through the CLI and HTTP API."""

import uuid

import httpx
import pytest

from tests.acceptance.conftest import manage, run_cli, unique_email


@pytest.mark.req("REQ-001")
@pytest.mark.spec("SPEC-001")
def test_req001_c1_operator_runs_create_admin_email_mobile() -> None:
    """REQ-001 criterion 1: WHEN the operator runs `create-admin` with an email or mobile number and no administrator exists THE SYSTEM SHALL create an active administrator account and print a one-time password-setup link."""
    scratch = {"DATABASE_PATH": f"/tmp/hvh-acceptance-{uuid.uuid4().hex}.db"}  # a fresh install: no admin yet
    try:
        assert manage("migrate", "--noinput", "-v", "0", env=scratch).returncode == 0
        by_email = manage("create-admin", "--email", unique_email("first"), env=scratch)
        assert by_email.returncode == 0, by_email.stderr
        assert "/invite/" in by_email.stdout and "single use" in by_email.stdout
        again = manage("create-admin", "--email", unique_email("second"), env=scratch)
        assert again.returncode != 0  # the first one was created as an administrator
    finally:
        run_cli(
            "rm", "-f", scratch["DATABASE_PATH"], scratch["DATABASE_PATH"] + "-wal", scratch["DATABASE_PATH"] + "-shm"
        )
    scratch = {"DATABASE_PATH": f"/tmp/hvh-acceptance-{uuid.uuid4().hex}.db"}
    try:
        assert manage("migrate", "--noinput", "-v", "0", env=scratch).returncode == 0
        by_phone = manage("create-admin", "--phone", "+14035550199", env=scratch)
        assert by_phone.returncode == 0, by_phone.stderr
        assert "/invite/" in by_phone.stdout
    finally:
        run_cli(
            "rm", "-f", scratch["DATABASE_PATH"], scratch["DATABASE_PATH"] + "-wal", scratch["DATABASE_PATH"] + "-shm"
        )


@pytest.mark.req("REQ-001")
@pytest.mark.spec("SPEC-001")
def test_req001_c2_create_admin_runs_administrator_already_exists() -> None:
    """REQ-001 criterion 2: WHEN `create-admin` runs and an administrator already exists THE SYSTEM SHALL refuse unless `--force` is given."""
    manage("create-admin", "--email", unique_email("existing"), "--force")  # make sure one exists
    refused = manage("create-admin", "--email", unique_email("refused"))
    assert refused.returncode != 0
    assert "already exists" in refused.stderr
    forced = manage("create-admin", "--email", unique_email("forced"), "--force")
    assert forced.returncode == 0 and "/invite/" in forced.stdout


@pytest.mark.req("REQ-001")
@pytest.mark.spec("SPEC-001")
def test_req001_c3_anyone_requests_account_creation_endpoint_without(client: httpx.Client) -> None:
    """REQ-001 criterion 3: WHEN anyone requests an account-creation endpoint without a valid invitation THE SYSTEM SHALL respond 404."""
    body = {"email": unique_email("signup"), "password": "a long enough passphrase"}
    for path in (
        "/v1/users",
        "/v1/accounts",
        "/v1/auth/sign-ups",
        "/v1/invitation-tokens/not-a-real-token/acceptances",
    ):
        response = client.post(path, json=body)
        assert response.status_code == 404, path
        assert response.headers["content-type"].startswith("application/problem+json")
    assert client.get("/v1/invitation-tokens/not-a-real-token").status_code == 404
