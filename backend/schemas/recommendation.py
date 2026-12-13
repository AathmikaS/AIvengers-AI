"""Recommendation input and response contracts."""

from pydantic import BaseModel, ConfigDict, Field


class RecommendationWeights(BaseModel):
    """Relative contribution of each transparent compatibility component."""

    required_skills: float = Field(default=0.45, ge=0, le=1)
    preferred_skills: float = Field(default=0.15, ge=0, le=1)
    interests: float = Field(default=0.20, ge=0, le=1)
    education: float = Field(default=0.10, ge=0, le=1)
    experience: float = Field(default=0.10, ge=0, le=1)


class CareerRecommendation(BaseModel):
    career_id: str
    title: str
    description: str
    education_requirement: str
    compatibility_score: float = Field(ge=0, le=1)
    required_skill_coverage: float = Field(ge=0, le=1)
    matched_required_skills: list[str]
    missing_required_skills: list[str]
    preferred_skill_coverage: float = Field(ge=0, le=1)
    matched_preferred_skills: list[str]
    interest_similarity: float = Field(ge=0, le=1)
    education_match: float = Field(ge=0, le=1)
    experience_relevance: float = Field(ge=0, le=1)
    matched_experience_terms: list[str]
    explanation: list[str]


class RecommendationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    student_id: int
    score_label: str = "Compatibility score (not a probability of getting a job)"
    recommendations: list[CareerRecommendation]
    message: str | None = None
