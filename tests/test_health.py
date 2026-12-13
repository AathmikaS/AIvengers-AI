"""Tests for the health API route contract."""

from fastapi.routing import APIRoute

from backend.main import app
from backend.routers.health import router as health_router
from backend.schemas.health import HealthResponse


def test_health_endpoint_returns_running_status() -> None:
    route = next(
        route
        for route in health_router.routes
        if isinstance(route, APIRoute) and route.path == "/health"
    )
    response = route.endpoint()

    assert "/health" in app.openapi()["paths"]
    assert "GET" in route.methods
    assert isinstance(response, HealthResponse)
    assert response.model_dump() == {
        "status": "ok",
        "message": "Application is running",
    }
