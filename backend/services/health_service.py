"""Health-check use case."""

from backend.schemas.health import HealthResponse


def get_health_status() -> HealthResponse:
    """Return the current process health status."""
    return HealthResponse(status="ok", message="Application is running")
