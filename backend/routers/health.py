"""Health-check API route."""

from fastapi import APIRouter

from backend.schemas.health import HealthResponse
from backend.services.health_service import get_health_status


router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def read_health() -> HealthResponse:
    """Report that the application process is running."""
    return get_health_status()
