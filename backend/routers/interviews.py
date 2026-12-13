"""Stateless interview practice endpoints."""

from fastapi import APIRouter, HTTPException

from backend.schemas.interview import (
    InterviewEvaluationRequest,
    InterviewEvaluationResponse,
    InterviewQuestionsResponse,
    InterviewRole,
)
from backend.services.career_catalog import load_careers
from backend.services.interview_service import evaluate_interview_answer, get_interview_questions


router = APIRouter(prefix="/interviews", tags=["interview preparation"])


@router.get("/roles", response_model=list[InterviewRole])
def list_interview_roles() -> list[InterviewRole]:
    return [InterviewRole(career_id=item["career_id"], title=item["title"]) for item in load_careers()]


@router.get("/roles/{career_id}/questions", response_model=InterviewQuestionsResponse)
def list_interview_questions(career_id: str) -> InterviewQuestionsResponse:
    try:
        return get_interview_questions(career_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/evaluate", response_model=InterviewEvaluationResponse)
def evaluate_answer(request: InterviewEvaluationRequest) -> InterviewEvaluationResponse:
    try:
        return evaluate_interview_answer(
            request.career_id,
            request.question_id,
            request.answer,
            allow_external_processing=request.allow_external_processing,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
