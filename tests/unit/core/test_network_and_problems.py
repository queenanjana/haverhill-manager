"""Unit tests for the network allowlist, request IDs and problem details (REQ-008, REQ-029)."""

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest, HttpResponse
from django.test import Client, override_settings

from core.middleware import NetworkAllowlistMiddleware, client_address


@pytest.mark.req("REQ-008")
def test_request_from_outside_allowed_networks_is_403(client: Client, db: None) -> None:
    response = client.get("/v1/health", REMOTE_ADDR="10.9.9.9")
    assert response.status_code == 403
    assert response.json()["type"].endswith("/network-not-allowed")


@pytest.mark.req("REQ-008")
def test_forwarded_for_trusted_only_from_proxy() -> None:
    request = HttpRequest()
    request.META = {"REMOTE_ADDR": "127.0.0.1", "HTTP_X_FORWARDED_FOR": "1.2.3.4, 192.168.1.5"}
    assert client_address(request, {"127.0.0.1"}) == "192.168.1.5"
    request.META["REMOTE_ADDR"] = "192.168.1.9"
    assert client_address(request, {"127.0.0.1"}) == "192.168.1.9"


@pytest.mark.req("REQ-008")
def test_refuses_to_start_without_allowed_networks() -> None:
    with override_settings(ALLOWED_NETWORKS=[]), pytest.raises(ImproperlyConfigured):
        NetworkAllowlistMiddleware(lambda request: HttpResponse())


@pytest.mark.req("REQ-029")
def test_health_reports_worker_and_request_id(client: Client, db: None) -> None:
    from core.tasks import beat

    stale = client.get("/v1/health")
    assert stale.status_code == 503 and stale.json()["worker"] == "stale"
    beat()
    response = client.get("/v1/health", HTTP_X_REQUEST_ID="abc-123")
    assert response.status_code == 200 and response.json()["database"] == "ok"
    assert response["X-Request-ID"] == "abc-123"


@pytest.mark.req("REQ-005")
def test_unknown_api_path_is_problem_json(client: Client, db: None) -> None:
    response = client.get("/v1/nothing-here")
    assert response.status_code == 404 and response["Content-Type"] == "application/problem+json"
