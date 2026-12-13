"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.database import engine
from backend.models import Base
from backend.routers.students import router as students_router
from backend.routers.health import router as health_router
from backend.routers.resumes import router as resumes_router
from backend.routers.recommendations import router as recommendations_router
from backend.routers.skill_gaps import router as skill_gaps_router
from backend.routers.learning_paths import router as learning_paths_router
from backend.routers.performance import router as performance_router
from backend.routers.admissions import router as admissions_router
from backend.routers.interviews import router as interviews_router
from backend.services.schema_migrations import migrate_student_profile_fields


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        """Create tables for registered models using the configured database."""
        Base.metadata.create_all(bind=engine)
        migrate_student_profile_fields(engine)
        yield

    application = FastAPI(
        title="AIvengers-AI API",
        description="Backend foundation for the AI-Powered Education & Career Intelligence Platform.",
        version="0.1.0",
        lifespan=lifespan,
    )

    application.include_router(health_router)
    application.include_router(students_router)
    application.include_router(resumes_router)
    application.include_router(recommendations_router)
    application.include_router(skill_gaps_router)
    application.include_router(learning_paths_router)
    application.include_router(performance_router)
    application.include_router(admissions_router)
    application.include_router(interviews_router)
    return application


app = create_app()
