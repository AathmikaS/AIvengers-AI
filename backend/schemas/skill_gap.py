"""Structured skill-gap request and response schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SkillGapStudentProfile(BaseModel):
    """Minimal profile input needed for skill matching."""

    model_config = ConfigDict(extra="forbid")
    skills: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)


class SkillGapRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    career_id: str = Field(min_length=1)
    student_profile: SkillGapStudentProfile


class SkillCoverage(BaseModel):
    matched: int
    total: int
    ratio: float = Field(ge=0, le=1)


class SkillCoverageBreakdown(BaseModel):
    required: SkillCoverage
    preferred: SkillCoverage
    overall: SkillCoverage
    calculation: str = "matched catalog skill requirements / total catalog skill requirements"


class ExistingCareerSkill(BaseModel):
    name: str
    applies_to: list[Literal["required", "preferred"]]


class MissingCareerSkill(BaseModel):
    name: str
    requirement_type: Literal["required", "preferred"]
    priority: Literal["high", "medium"]
    why_it_matters: str


class SkillGapResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    career_id: str
    career_title: str
    skills_already_have: list[ExistingCareerSkill]
    missing_required_skills: list[MissingCareerSkill]
    missing_preferred_skills: list[MissingCareerSkill]
    coverage: SkillCoverageBreakdown
