"""Student management API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas.student import StudentCreate, StudentRead, StudentUpdate
from backend.services import student_service
from backend.services.student_service import DuplicateStudentEmailError


router = APIRouter(prefix="/students", tags=["students"])
DbSession = Annotated[Session, Depends(get_db)]


def _get_or_404(db: Session, student_id: int):
    student = student_service.get_student(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@router.post("", response_model=StudentRead, status_code=status.HTTP_201_CREATED)
def create_student(data: StudentCreate, db: DbSession) -> StudentRead:
    try:
        return student_service.create_student(db, data)
    except DuplicateStudentEmailError:
        raise HTTPException(status_code=409, detail="A student with this email already exists") from None


@router.get("", response_model=list[StudentRead])
def list_students(
    db: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[StudentRead]:
    return student_service.list_students(db, skip=skip, limit=limit)


@router.get("/{student_id}", response_model=StudentRead)
def read_student(student_id: int, db: DbSession) -> StudentRead:
    return _get_or_404(db, student_id)


@router.put("/{student_id}", response_model=StudentRead)
def replace_student(student_id: int, data: StudentUpdate, db: DbSession) -> StudentRead:
    student = _get_or_404(db, student_id)
    try:
        return student_service.update_student(db, student, data)
    except DuplicateStudentEmailError:
        raise HTTPException(status_code=409, detail="A student with this email already exists") from None


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(student_id: int, db: DbSession) -> Response:
    student_service.delete_student(db, _get_or_404(db, student_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
