"""Admission question and cited answer schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AdmissionQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=1500)


class AdmissionSource(BaseModel):
    document_name: str
    page_number: int | None = None
    line_start: int | None = None
    line_end: int | None = None
    excerpt: str
    relevance_score: float = Field(ge=0, le=1)


class AdmissionAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str
    answer_mode: Literal["gemini", "local_evidence_fallback", "unverified"]
    verified_from_documents: bool
    sources: list[AdmissionSource]
    message: str | None = None
