"""Personalized learning roadmap endpoint."""

from fastapi import APIRouter, HTTPException

from backend.schemas.learning_path import LearningPathRequest, LearningPathResponse
from backend.services.learning_path_service import generate_learning_path
from backend.services.skill_gap_service import UnknownCareerError


router = APIRouter(prefix="/learning-paths", tags=["learning paths"])


@router.post("/generate", response_model=LearningPathResponse)
def create_learning_path(request: LearningPathRequest) -> LearningPathResponse:
    try:
        return generate_learning_path(
            request.student_profile.model_dump(),
            request.career_id,
            request.available_hours_per_week,
        )
    except UnknownCareerError:
        raise HTTPException(status_code=404, detail="Career not found") from None
