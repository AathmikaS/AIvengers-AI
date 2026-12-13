"""Environment-backed application settings."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    """Settings needed to start the backend foundation."""

    database_url: str
    admin_api_token: str
    app_env: str
    resume_max_upload_bytes: int
    resume_storage_dir: Path
    gemini_enabled: bool
    gemini_api_key: str
    gemini_model: str
    admission_external_processing_allowed: bool
    admission_documents_dir: Path
    admission_index_path: Path
    interview_external_processing_allowed: bool


def get_settings() -> Settings:
    """Build settings from the process environment and optional .env file."""
    database_url = os.getenv("DATABASE_URL", "sqlite:///./data/aivengers_ai.db").strip()
    app_env = os.getenv("APP_ENV", "development").strip() or "development"
    try:
        resume_max_upload_bytes = int(os.getenv("RESUME_MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
    except ValueError:
        resume_max_upload_bytes = 10 * 1024 * 1024
    resume_max_upload_bytes = max(1, resume_max_upload_bytes)
    resume_storage_dir = Path(os.getenv("RESUME_STORAGE_DIR", str(PROJECT_ROOT / "data" / "private_resumes")))
    gemini_enabled = os.getenv("GEMINI_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}
    gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model = os.getenv("GEMINI_MODEL", "").strip()
    admission_external_processing_allowed = (
        os.getenv("ADMISSION_EXTERNAL_PROCESSING_ALLOWED", "false").strip().lower()
        in {"1", "true", "yes", "on"}
    )
    admission_documents_dir = Path(
        os.getenv("ADMISSION_DOCUMENTS_DIR", str(PROJECT_ROOT / "data" / "admission_documents" / "approved"))
    )
    admission_index_path = Path(
        os.getenv("ADMISSION_INDEX_PATH", str(PROJECT_ROOT / "models" / "admission_rag_index.joblib"))
    )
    interview_external_processing_allowed = (
        os.getenv("INTERVIEW_EXTERNAL_PROCESSING_ALLOWED", "false").strip().lower()
        in {"1", "true", "yes", "on"}
    )

    if not database_url:
        database_url = "sqlite:///./data/aivengers_ai.db"

    return Settings(
        database_url=database_url,
        admin_api_token=os.getenv("CAREERPATH_ADMIN_TOKEN", "").strip(),
        app_env=app_env,
        resume_max_upload_bytes=resume_max_upload_bytes,
        resume_storage_dir=resume_storage_dir,
        gemini_enabled=gemini_enabled,
        gemini_api_key=gemini_api_key,
        gemini_model=gemini_model,
        admission_external_processing_allowed=admission_external_processing_allowed,
        admission_documents_dir=admission_documents_dir,
        admission_index_path=admission_index_path,
        interview_external_processing_allowed=interview_external_processing_allowed,
    )


settings = get_settings()
