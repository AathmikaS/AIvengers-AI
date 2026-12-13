"""Database operations for student records."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models.student import Student
from backend.schemas.student import StudentCreate, StudentUpdate


class DuplicateStudentEmailError(Exception):
    """Raised when a student email is already in use."""


def create_student(db: Session, data: StudentCreate) -> Student:
    student = Student(**data.model_dump())
    db.add(student)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateStudentEmailError from exc
    db.refresh(student)
    return student


def list_students(db: Session, *, skip: int = 0, limit: int = 100) -> list[Student]:
    return list(db.scalars(select(Student).order_by(Student.student_id).offset(skip).limit(limit)))


def get_student(db: Session, student_id: int) -> Student | None:
    return db.get(Student, student_id)


def update_student(db: Session, student: Student, data: StudentUpdate) -> Student:
    for field, value in data.model_dump().items():
        setattr(student, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateStudentEmailError from exc
    db.refresh(student)
    return student


def delete_student(db: Session, student: Student) -> None:
    db.delete(student)
    db.commit()
