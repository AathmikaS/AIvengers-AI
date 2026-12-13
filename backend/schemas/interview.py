"""Structured interview practice request and feedback contracts."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


InterviewCategory = Literal["technical", "behavioral", "situational"]


class InterviewQuestion(BaseModel):
    question_id: str
    category: InterviewCategory
    question: str
    focus: list[str]


class InterviewRole(BaseModel):
    career_id: str
    title: str


class InterviewQuestionsResponse(BaseModel):
    career_id: str
    career_title: str
    questions: list[InterviewQuestion]


class InterviewEvaluationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    career_id: str = Field(min_length=1, max_length=100)
    question_id: str = Field(min_length=1, max_length=150)
    answer: str = Field(min_length=1, max_length=12000)
    # Explicit learner consent is required because the answer may contain personal information.
    allow_external_processing: bool = False

    @field_validator("answer", "career_id", "question_id")
    @classmethod
    def trim_nonempty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field cannot be blank")
        return cleaned


class RubricScores(BaseModel):
    relevance: int = Field(ge=1, le=5)
    technical_correctness: int = Field(ge=1, le=5)
    clarity: int = Field(ge=1, le=5)
    completeness: int = Field(ge=1, le=5)


class InterviewEvaluationResponse(BaseModel):
    career_id: str
    career_title: str
    question_id: str
    answer_mode: Literal["gemini", "local_fallback"]
    score_label: str = "Practice feedback rubric (not an objective employability measure)"
    scores: RubricScores
    rationale: dict[str, str]
    strengths: list[str]
    improvement_areas: list[str]
    stronger_answer_example: str
    feedback_note: str
