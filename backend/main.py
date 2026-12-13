"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.database import engine
from backend.models import Base
from backend.routers.students import router as students_router
from backend.routers.health import router as health_router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        """Create tables for registered models using the configured database."""
        Base.metadata.create_all(bind=engine)
        yield

    application = FastAPI(
        title="AIvengers-AI API",
        description="Backend foundation for the AI-Powered Education & Career Intelligence Platform.",
        version="0.1.0",
        lifespan=lifespan,
    )

    application.include_router(health_router)
    application.include_router(students_router)
    return application


app = create_app()
