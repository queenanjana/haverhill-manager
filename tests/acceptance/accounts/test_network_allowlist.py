"""Acceptance tests for REQ-008 (SPEC-001): one test per acceptance criterion.

Staging allows only the test host's network; the test-doubles container sits outside ALLOWED_NETWORKS.
"""

import json
import os
from urllib.parse import urlsplit

import pytest

from tests.acceptance.conftest import run_cli, run_in_doubles, setting


@pytest.mark.req("REQ-008")
@pytest.mark.spec("SPEC-001")
def test_req008_c1_request_arrives_address_outside_allowed_networks(base_url: str) -> None:
    """REQ-008 criterion 1: WHEN a request arrives from an address outside `ALLOWED_NETWORKS` THE SYSTEM SHALL respond 403 without processing it."""
    host = urlsplit(base_url).hostname or ""
    internal = setting("STAGING_APP_INTERNAL_URL")
    result = run_in_doubles(
        "curl",
        "-sk",
        "-H",
        f"Host: {host}",
        "-w",
        "\n%{http_code}",
        "-X",
        "POST",
        "-H",
        "Content-Type: application/json",
        "--data",
        '{"identifier": "x@acceptance.test", "password": "x"}',
        f"{internal}/v1/auth/sessions",
    )
    body, _, status = result.stdout.rpartition("\n")
    assert status == "403"
    assert json.loads(body)["type"].endswith("/network-not-allowed")


@pytest.mark.req("REQ-008")
@pytest.mark.spec("SPEC-001")
def test_req008_c2_server_starts_without_allowed_networks_set() -> None:
    """REQ-008 criterion 2: WHEN the server starts without `ALLOWED_NETWORKS` set THE SYSTEM SHALL refuse to start."""
    app = os.environ.get("STAGING_APP_HOME", "/opt/haverhill")
    result = run_cli(
        "runuser",
        "-u",
        "haverhill",
        "--",
        "env",
        "-i",
        "PATH=/usr/bin:/bin",
        "DJANGO_SECRET_KEY=acceptance-test-only",
        "DATABASE_PATH=/tmp/hvh-no-networks.db",
        "timeout",
        "60",
        f"{app}/venv/bin/gunicorn",
        "--chdir",
        f"{app}/app/backend",
        "config.wsgi",
        "--preload",
        "--bind",
        "127.0.0.1:0",
    )
    assert result.returncode not in (0, 124), "the server started (or kept running) without ALLOWED_NETWORKS"
    assert "ALLOWED_NETWORKS" in result.stdout + result.stderr
