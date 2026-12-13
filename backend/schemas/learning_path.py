"""Learning path request and response schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class LearningStudentProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    skills: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    education_level: str = ""
    interests: list[str] = Field(default_factory=list)


class LearningPathRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    career_id: str = Field(min_length=1)
    student_profile: LearningStudentProfile
    available_hours_per_week: int = Field(ge=1, le=168)


class LearningResource(BaseModel):
    title: str
    provider: str
    url: HttpUrl
    verified_on: str


class LearningStep(BaseModel):
    skill: str
    requirement_type: Literal["required", "preferred"]
    priority: Literal["high", "medium"]
    prerequisites: list[str]
    learning_objectives: list[str]
    estimated_study_hours: int = Field(ge=1)
    estimated_effort_is_approximate: bool = True
    suggested_project_exercises: list[str]
    resources: list[LearningResource]
    resource_status: Literal["curated", "not_curated"]


class LearningStage(BaseModel):
    name: Literal["beginner", "intermediate", "advanced"]
    steps: list[LearningStep]
    estimated_study_hours: int
    estimated_weeks: int


class LearningPathResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    career_id: str
    career_title: str
    compatibility_score: float | None = Field(default=None, ge=0, le=1)
    available_hours_per_week: int
    time_estimates_are_approximate: bool = True
    estimate_note: str = (
        "Study hours are approximate planning estimates; actual effort varies with prior knowledge, "
        "practice pace, and resource format."
    )
    total_estimated_study_hours: int
    estimated_duration_weeks: int
    stages: list[LearningStage]
    message: str | None = None
