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
    app_env: str


def get_settings() -> Settings:
    """Build settings from the process environment and optional .env file."""
    database_url = os.getenv("DATABASE_URL", "sqlite:///./data/aivengers_ai.db").strip()
    app_env = os.getenv("APP_ENV", "development").strip() or "development"

    if not database_url:
        database_url = "sqlite:///./data/aivengers_ai.db"

    return Settings(database_url=database_url, app_env=app_env)


settings = get_settings()
