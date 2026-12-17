"""The app serves the committed contract, reports its version, and every error is a Problem."""

import pytest
import yaml
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.contract import Health, Problem
from app.errors import ApiError
from app.main import CONTRACT_PATH, create_app

SPEC = yaml.safe_load(CONTRACT_PATH.read_text())
CONTRACT_CODES = {
    "invalid_request",
    "not_found",
    "file_too_large",
    "unsupported_media_type",
    "unreadable_document",
    "internal_error",
}


@pytest.fixture
def client():
    app = create_app()

    # Routes that exist only in this test, to trigger each kind of failure.
    @app.post("/_test/validate")
    def validate(body: Health):
        return body

    @app.get("/_test/api-error")
    def api_error():
        raise ApiError(413, "file_too_large", "The file is over 10 MB.")

    @app.get("/_test/http-415")
    def http_415():
        raise HTTPException(415, "Only PDF and XLSX files are accepted.")

    @app.get("/_test/boom")
    def boom():
        raise RuntimeError("unexpected")

    return TestClient(app, raise_server_exceptions=False)


def assert_problem(resp, status: int, code: str) -> Problem:
    assert resp.status_code == status, resp.text
    assert set(resp.json()) == {"code", "message"}, resp.json()
    body = Problem.model_validate(resp.json())
    assert body.code == code
    assert body.code in CONTRACT_CODES
    assert body.message
    return body


def test_openapi_json_is_the_committed_contract(client):
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    assert resp.json() == SPEC


def test_health_reports_contract_version(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = Health.model_validate(resp.json())
    assert body.status == "ok"
    assert body.contract_version == SPEC["info"]["version"] == "0.1.0"


def test_unknown_path_is_not_found(client):
    assert_problem(client.get("/no/such/path"), 404, "not_found")


def test_wrong_method_is_invalid_request(client):
    resp = client.post("/health")
    assert_problem(resp, 405, "invalid_request")
    assert "GET" in resp.headers.get("allow", "")


def test_validation_error_is_invalid_request(client):
    body = assert_problem(client.post("/_test/validate", json={"status": "nope"}), 422, "invalid_request")
    assert "contract_version" in body.message


def test_api_error_keeps_its_code(client):
    assert_problem(client.get("/_test/api-error"), 413, "file_too_large")


def test_framework_http_exception_maps_to_contract_code(client):
    assert_problem(client.get("/_test/http-415"), 415, "unsupported_media_type")


def test_unhandled_error_is_internal_error_without_leaking_details(client):
    body = assert_problem(client.get("/_test/boom"), 500, "internal_error")
    assert "unexpected" not in body.message
