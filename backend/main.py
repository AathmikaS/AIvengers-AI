"""FastAPI application entry point."""

from fastapi import FastAPI

from backend.routers.health import router as health_router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title="AIvengers-AI API",
        description="Backend foundation for the AI-Powered Education & Career Intelligence Platform.",
        version="0.1.0",
    )
    application.include_router(health_router)
    return application


app = create_app()
