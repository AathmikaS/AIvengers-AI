"""Structured output from deterministic resume text extraction."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class ExtractedSkill(BaseModel):
    """A normalized dictionary skill with its source evidence."""

    name: str
    category: Literal["technical_skills", "tools", "soft_skills"]
    evidence: list[str]


class ResumeAnalysis(BaseModel):
    """Information explicitly present in a resume; unknown fields stay empty."""

    model_config = ConfigDict(extra="forbid")
    candidate_name: str | None = None
    email: str | None = None
    skills: list[ExtractedSkill]
    education: list[str]
    experience: list[str]
    projects: list[str]
