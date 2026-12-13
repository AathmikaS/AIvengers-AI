"""Cross-module student journey response contracts."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from backend.schemas.interview import InterviewQuestionsResponse
from backend.schemas.learning_path import LearningPathResponse
from backend.schemas.performance import AcademicPerformancePrediction
from backend.schemas.recommendation import RecommendationResponse
from backend.schemas.skill_gap import SkillGapResponse


class JourneyProfileStatus(BaseModel):
    status: Literal["ready", "incomplete"]
    missing_fields: list[str]


class JourneyPerformanceStatus(BaseModel):
    status: Literal["available", "insufficient_data", "invalid_data", "model_unavailable"]
    prediction: AcademicPerformancePrediction | None = None
    message: str


class StudentJourneyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    student_id: int
    profile: JourneyProfileStatus
    recommendations: RecommendationResponse
    selected_career_id: str | None = None
    skill_gap: SkillGapResponse | None = None
    learning_path: LearningPathResponse | None = None
    interview_questions: InterviewQuestionsResponse | None = None
    performance: JourneyPerformanceStatus
    next_steps: list[str]


class ResumeProfileImportResponse(BaseModel):
    student_id: int
    normalized_skills_added: list[str]
    experience_entries_added: int
    message: str
