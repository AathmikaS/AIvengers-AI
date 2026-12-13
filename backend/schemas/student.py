"""Validation and serialization schemas for students."""

import re
from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StudentFields(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=254)
    date_of_birth: date
    education_level: str = Field(min_length=1, max_length=100)
    skills: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    academic_results: dict[str, Any] = Field(default_factory=dict)
    interests: list[str] = Field(default_factory=list)

    @field_validator("full_name", "education_level", mode="before")
    @classmethod
    def trim_required_text(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", normalized):
            raise ValueError("A valid email address is required")
        return normalized

    @field_validator("date_of_birth")
    @classmethod
    def validate_birth_date(cls, value: date) -> date:
        if value >= date.today():
            raise ValueError("Date of birth must be in the past")
        return value

    @field_validator("interests")
    @classmethod
    def validate_interests(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item for item in cleaned):
            raise ValueError("Interests must not be blank")
        return cleaned

    @field_validator("skills", "experience", mode="before")
    @classmethod
    def validate_profile_items(cls, values: Any) -> Any:
        if not isinstance(values, list):
            return values
        cleaned = [item.strip() if isinstance(item, str) else item for item in values]
        if any(not isinstance(item, str) or not item for item in cleaned):
            raise ValueError("Skills and experience entries must be non-blank text")
        return cleaned


class StudentCreate(StudentFields):
    """Fields required to create a student profile."""


class StudentUpdate(StudentFields):
    """Fields accepted when replacing a student profile."""


class StudentRead(StudentFields):
    """Student profile returned by the API."""

    model_config = ConfigDict(from_attributes=True)
    student_id: int


class StudentCreated(StudentRead):
    """Creation response; the owner token is shown once and never stored in plaintext."""

    access_token: str
