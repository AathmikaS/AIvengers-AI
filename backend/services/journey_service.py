"""Validated orchestration across the existing CareerPath AI module services."""

from pydantic import ValidationError
from sqlalchemy.orm import Session

from backend.models.student import Student
from backend.schemas.journey import (
    JourneyPerformanceStatus,
    JourneyProfileStatus,
    StudentJourneyResponse,
)
from backend.schemas.performance import AcademicPerformanceInput
from backend.services import recommendation_service, student_service
from backend.services.career_catalog import load_careers
from backend.services.interview_service import get_interview_questions
from backend.services.learning_path_service import generate_learning_path
from backend.services.performance_prediction_service import predict_performance
from backend.services.skill_gap_service import UnknownCareerError, analyze_skill_gap


class StudentNotFoundError(LookupError):
    """Requested profile does not exist."""


def build_student_journey(
    db: Session,
    student_id: int,
    *,
    career_id: str | None = None,
    available_hours_per_week: int = 5,
) -> StudentJourneyResponse:
    student = student_service.get_student(db, student_id)
    if student is None:
        raise StudentNotFoundError(student_id)

    profile = {
        "skills": student.skills or [],
        "experience": student.experience or [],
        "education_level": student.education_level or "",
        "interests": student.interests or [],
    }
    missing_fields = []
    if not profile["skills"]:
        missing_fields.append("skills (add them to the profile or import a resume)")
    if not profile["education_level"]:
        missing_fields.append("education_level")
    if not profile["interests"]:
        missing_fields.append("interests")
    recommendations = recommendation_service.recommend_careers(
        profile, student_id=student.student_id
    )

    skill_gap = learning_path = interview_questions = None
    if career_id is not None:
        known_careers = {item["career_id"] for item in load_careers()}
        if career_id not in known_careers:
            raise UnknownCareerError(career_id)
        skill_gap = analyze_skill_gap(profile, career_id)
        learning_path = generate_learning_path(profile, career_id, available_hours_per_week)
        interview_questions = get_interview_questions(career_id)

    academic_data = student.academic_results or {}
    if not academic_data:
        performance = JourneyPerformanceStatus(
            status="insufficient_data",
            prediction=None,
            message="No academic prediction was made; enter the complete supported academic feature set first.",
        )
    else:
        try:
            validated_academics = AcademicPerformanceInput.model_validate(academic_data)
        except ValidationError:
            performance = JourneyPerformanceStatus(
                status="invalid_data",
                prediction=None,
                message="Stored academic results do not match the supported prediction inputs; no prediction was made.",
            )
        else:
            try:
                prediction = predict_performance(validated_academics)
            except RuntimeError:
                performance = JourneyPerformanceStatus(
                    status="model_unavailable",
                    prediction=None,
                    message="Academic data is valid, but the trained prediction model is unavailable.",
                )
            else:
                performance = JourneyPerformanceStatus(
                    status="available",
                    prediction=prediction,
                    message="Experimental academic estimate for supportive discussion only.",
                )

    next_steps = []
    if not profile["skills"]:
        next_steps.append("Import a resume with POST /students/{student_id}/resume or add profile skills.")
    if not profile["interests"]:
        next_steps.append("Add interests to the student profile to improve career matching.")
    if recommendations.recommendations and career_id is None:
        next_steps.append("Select a career_id from recommendations to view skill gaps, a learning path, and interview practice questions.")
    if career_id is not None:
        next_steps.append(f"Practice a question from /interviews/roles/{career_id}/questions and submit it to /interviews/evaluate.")
    next_steps.append("Ask admission questions with POST /admissions/ask.")

    return StudentJourneyResponse(
        student_id=student.student_id,
        profile=JourneyProfileStatus(status="incomplete" if missing_fields else "ready", missing_fields=missing_fields),
        recommendations=recommendations,
        selected_career_id=career_id,
        skill_gap=skill_gap,
        learning_path=learning_path,
        interview_questions=interview_questions,
        performance=performance,
        next_steps=next_steps,
    )
