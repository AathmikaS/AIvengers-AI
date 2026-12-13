"""Student management API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas.student import StudentCreate, StudentCreated, StudentRead, StudentUpdate
from backend.schemas.journey import ResumeProfileImportResponse, StudentJourneyResponse
from backend.schemas.resume import ResumeAnalysis
from backend.services.journey_service import StudentNotFoundError, build_student_journey
from backend.services import student_service
from backend.services.student_service import DuplicateStudentEmailError
from backend.services.resume_errors import ResumeInputError, ScannedPdfError
from backend.services.resume_service import analyze_upload
from backend.services.skill_gap_service import UnknownCareerError
from backend.services.student_auth import new_access_token, require_admin, require_student_owner, token_hash


router = APIRouter(prefix="/students", tags=["students"])
DbSession = Annotated[Session, Depends(get_db)]


def _get_or_404(db: Session, student_id: int):
    student = student_service.get_student(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@router.post("", response_model=StudentCreated, status_code=status.HTTP_201_CREATED)
def create_student(data: StudentCreate, db: DbSession) -> StudentCreated:
    access_token = new_access_token()
    try:
        created = student_service.create_student(db, data, access_token_hash=token_hash(access_token))
        profile = StudentRead.model_validate(created).model_dump()
        return StudentCreated.model_validate({**profile, "access_token": access_token})
    except DuplicateStudentEmailError:
        raise HTTPException(status_code=409, detail="A student with this email already exists") from None


@router.get("", response_model=list[StudentRead])
def list_students(
    db: DbSession,
    _admin: None = Depends(require_admin),
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[StudentRead]:
    return student_service.list_students(db, skip=skip, limit=limit)


@router.get("/{student_id}", response_model=StudentRead, dependencies=[Depends(require_student_owner)])
def read_student(student_id: int, db: DbSession) -> StudentRead:
    return _get_or_404(db, student_id)


@router.put("/{student_id}", response_model=StudentRead, dependencies=[Depends(require_student_owner)])
def replace_student(student_id: int, data: StudentUpdate, db: DbSession) -> StudentRead:
    student = _get_or_404(db, student_id)
    try:
        return student_service.update_student(db, student, data)
    except DuplicateStudentEmailError:
        raise HTTPException(status_code=409, detail="A student with this email already exists") from None


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_student_owner)])
def delete_student(student_id: int, db: DbSession) -> Response:
    student_service.delete_student(db, _get_or_404(db, student_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{student_id}/resume", response_model=ResumeProfileImportResponse, dependencies=[Depends(require_student_owner)])
async def import_student_resume(
    student_id: int,
    db: DbSession,
    file: UploadFile = File(...),
) -> ResumeProfileImportResponse:
    """Extract transient resume data and merge normalized skills/experience into the profile."""
    student = student_service.get_student(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    try:
        analysis: ResumeAnalysis = await analyze_upload(file)
    except ScannedPdfError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ResumeInputError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    added_skills, added_experience = student_service.merge_resume_profile(db, student, analysis)
    return ResumeProfileImportResponse(
        student_id=student_id,
        normalized_skills_added=added_skills,
        experience_entries_added=added_experience,
        message="Resume bytes and extracted full text were discarded after profile import.",
    )


@router.get("/{student_id}/journey", response_model=StudentJourneyResponse, dependencies=[Depends(require_student_owner)])
def student_journey(
    student_id: int,
    db: DbSession,
    career_id: str | None = None,
    available_hours_per_week: int = Query(default=5, ge=1, le=168),
) -> StudentJourneyResponse:
    """Compose recommendations and optional selected-career tools for one stored profile."""
    try:
        return build_student_journey(
            db,
            student_id,
            career_id=career_id,
            available_hours_per_week=available_hours_per_week,
        )
    except StudentNotFoundError:
        raise HTTPException(status_code=404, detail="Student not found") from None
    except UnknownCareerError:
        raise HTTPException(status_code=404, detail="Career not found") from None


@router.post("/{student_id}/access-token", response_model=StudentCreated, dependencies=[Depends(require_admin)])
def issue_student_access_token(student_id: int, db: DbSession) -> StudentCreated:
    """Issue/rotate a student's owner credential; administrator-only recovery operation."""
    student = _get_or_404(db, student_id)
    access_token = new_access_token()
    student.access_token_hash = token_hash(access_token)
    db.commit()
    db.refresh(student)
    profile = StudentRead.model_validate(student).model_dump()
    return StudentCreated.model_validate({**profile, "access_token": access_token})
