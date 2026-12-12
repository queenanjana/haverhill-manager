"""Shared fixtures for acceptance tests: black box, through public interfaces only.

REQ-001 to REQ-042 (SPEC-001): the base URL and test accounts come from the environment, never hardcoded.
"""

import os

import pytest


@pytest.fixture(scope="session")
def base_url() -> str:
    url = os.environ.get("ACCEPTANCE_BASE_URL", "")
    if not url:
        pytest.skip("ACCEPTANCE_BASE_URL is not set")
    return url.rstrip("/")
