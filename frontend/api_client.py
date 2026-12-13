"""Small HTTP client for the existing FastAPI API; no domain logic lives here."""

from __future__ import annotations

import os
from typing import Any

import httpx


class APIError(Exception):
    """User-displayable API or connectivity error."""


class APIClient:
    def __init__(self, base_url: str | None = None, *, transport: httpx.BaseTransport | None = None):
        self.base_url = (base_url or os.getenv("CAREERPATH_API_URL", "http://127.0.0.1:8000")).rstrip("/")
        self._client = httpx.Client(base_url=self.base_url, timeout=60.0, transport=transport)
        self._access_token: str | None = None

    def set_access_token(self, token: str | None) -> None:
        self._access_token = token.strip() if token and token.strip() else None

    def close(self) -> None:
        self._client.close()

    def request(self, method: str, path: str, **kwargs: Any) -> Any:
        headers = dict(kwargs.pop("headers", {}) or {})
        if self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"
        try:
            response = self._client.request(method, path, headers=headers, **kwargs)
        except httpx.TimeoutException as exc:
            raise APIError("The API took too long to respond. Please try again.") from exc
        except httpx.RequestError as exc:
            raise APIError(
                f"Could not reach the backend at {self.base_url}. Confirm that FastAPI is running."
            ) from exc
        if response.is_error:
            message = self._error_message(response)
            raise APIError(f"Request failed ({response.status_code}): {message}")
        if response.status_code == 204 or not response.content:
            return None
        try:
            return response.json()
        except ValueError as exc:
            raise APIError("The backend returned an unreadable response.") from exc

    @staticmethod
    def _error_message(response: httpx.Response) -> str:
        try:
            payload = response.json()
        except ValueError:
            return "The backend could not complete this request."
        detail = payload.get("detail", payload.get("message", "")) if isinstance(payload, dict) else ""
        if isinstance(detail, list):
            return "; ".join(
                f"{'.'.join(str(part) for part in item.get('loc', []) if part != 'body')}: {item.get('msg', 'Invalid value')}"
                for item in detail
                if isinstance(item, dict)
            ) or "Some submitted values are invalid."
        if isinstance(detail, str) and detail:
            return detail
        return "The backend could not complete this request."

    def get(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        return self.request("GET", path, params=params)

    def post(self, path: str, *, json: Any = None, data: Any = None, files: Any = None) -> Any:
        return self.request("POST", path, json=json, data=data, files=files)

    def put(self, path: str, *, json: Any) -> Any:
        return self.request("PUT", path, json=json)

    def delete(self, path: str) -> Any:
        return self.request("DELETE", path)
