"""Career recommendation endpoint for a stored student profile."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas.recommendation import RecommendationResponse
from backend.services import recommendation_service, student_service
from backend.services.student_auth import require_student_owner


router = APIRouter(prefix="/students", tags=["career recommendations"])


@router.get("/{student_id}/recommendations", response_model=RecommendationResponse, dependencies=[Depends(require_student_owner)])
def student_recommendations(student_id: int, db: Session = Depends(get_db)) -> RecommendationResponse:
    student = student_service.get_student(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return recommendation_service.recommend_careers(
        {
            "skills": student.skills or [],
            "education_level": student.education_level,
            "interests": student.interests or [],
            "experience": student.experience or [],
        },
        student_id=student.student_id,
    )
