"""The frontend HTTP adapter formats API errors and sends expected payloads."""

import httpx
import pytest

from frontend.api_client import APIClient, APIError


def test_api_client_uses_configured_url_and_json() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("http://backend.test/students/7/journey")
        assert request.method == "GET"
        return httpx.Response(200, json={"student_id": 7, "profile": {"status": "ready"}})

    client = APIClient("http://backend.test/", transport=httpx.MockTransport(handler))
    try:
        assert client.get("/students/7/journey")["student_id"] == 7
    finally:
        client.close()


def test_api_validation_errors_are_readable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(422, json={"detail": [{"loc": ["body", "email"], "msg": "Field required"}]})

    client = APIClient(transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(APIError, match="email: Field required"):
            client.post("/students", json={})
    finally:
        client.close()


def test_api_client_uploads_multipart_file() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = request.read().decode("latin-1")
        assert "filename=\"resume.pdf\"" in body
        assert "application/pdf" in body
        return httpx.Response(200, json={"skills": ["Python"]})

    client = APIClient(transport=httpx.MockTransport(handler))
    try:
        result = client.post("/resumes/analyze", files={"file": ("resume.pdf", b"pdf", "application/pdf")})
        assert result == {"skills": ["Python"]}
    finally:
        client.close()


def test_api_clients_keep_student_tokens_isolated() -> None:
    observed = []

    def handler(request: httpx.Request) -> httpx.Response:
        observed.append(request.headers.get("Authorization"))
        return httpx.Response(200, json={"ok": True})

    first = APIClient(transport=httpx.MockTransport(handler))
    second = APIClient(transport=httpx.MockTransport(handler))
    first.set_access_token("owner-one")
    second.set_access_token("owner-two")
    try:
        first.get("/students/1")
        second.get("/students/2")
    finally:
        first.close()
        second.close()
    assert observed == ["Bearer owner-one", "Bearer owner-two"]
