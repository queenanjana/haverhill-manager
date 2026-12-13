"""Integration tests for REQ-032 (SPEC-001): the staging LXC container built by deploy/lxc/setup.sh.

White box against the real container (Incus CLI, systemd, Caddy). Run after scripts/test/staging-up.sh.
"""

import os
import shlex
import subprocess
import time
from pathlib import Path

import httpx
import pytest

STAGING_ENV = Path(__file__).resolve().parents[2] / "test-runs" / "staging.env"


def staging(name: str) -> str:
    if STAGING_ENV.is_file():
        for line in STAGING_ENV.read_text("utf-8").splitlines():
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())
    value = os.environ.get(name, "")
    if not value:
        pytest.skip(f"{name} is not set (run scripts/test/staging-up.sh)")
    return value


def in_app(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        shlex.split(staging("STAGING_APP_EXEC")) + list(args), capture_output=True, text=True, timeout=300
    )


def healthy(base: str, ca: str) -> bool:
    try:
        return httpx.get(f"{base}/v1/health", verify=ca, timeout=5).status_code == 200
    except httpx.HTTPError:
        return False


@pytest.mark.req("REQ-032")
@pytest.mark.spec("SPEC-001")
def test_req032_c1_container_boots() -> None:
    """REQ-032 criterion 1: WHEN the container boots THE SYSTEM SHALL start the web and worker services and apply pending migrations."""
    base, ca = staging("ACCEPTANCE_BASE_URL"), staging("ACCEPTANCE_CA_BUNDLE")
    container = f"{staging('STAGING_REMOTE')}:{staging('STAGING_APP')}"
    subprocess.run(["incus", "restart", container], check=True, timeout=180)
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline and not healthy(base, ca):
        time.sleep(2)
    for service in ("caddy", "haverhill-web", "haverhill-worker"):
        assert in_app("systemctl", "is-active", service).stdout.strip() == "active", service
    plan = in_app("haverhill-manage", "showmigrations", "--plan")
    assert plan.returncode == 0 and "[ ]" not in plan.stdout and "[X]" in plan.stdout
    assert httpx.get(f"{base}/v1/health", verify=ca, timeout=10).json()["worker"] == "ok"


@pytest.mark.req("REQ-032")
@pytest.mark.spec("SPEC-001")
def test_req032_c2_device_home_network_tailnet_opens_app() -> None:
    """REQ-032 criterion 2: WHEN a device on the home network, or on the tailnet, opens the app's address THE SYSTEM SHALL serve it over HTTPS with a certificate the device trusts."""
    base, ca = staging("ACCEPTANCE_BASE_URL"), staging("ACCEPTANCE_CA_BUNDLE")
    page = httpx.get(f"{base}/", verify=ca, timeout=10)  # verified against the installed root certificate
    assert page.status_code == 200 and '<div id="root">' in page.text
    with pytest.raises(httpx.ConnectError):
        httpx.get(f"{base}/v1/health", verify=True, timeout=10)  # an untrusting device refuses it
    served_root = httpx.get(f"{base}/ca.crt", verify=ca, timeout=10).text.strip()
    assert served_root == Path(ca).read_text("utf-8").strip()
    plain = base.replace("https://", "http://", 1)
    with pytest.raises(httpx.HTTPError):
        httpx.get(f"{plain}/v1/health", timeout=10).raise_for_status()
