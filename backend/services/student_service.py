"""Database operations for student records."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models.student import Student
from backend.schemas.student import StudentCreate, StudentUpdate
from backend.schemas.resume import ResumeAnalysis
from backend.services.skill_extractor import normalize_skill_names


class DuplicateStudentEmailError(Exception):
    """Raised when a student email is already in use."""


def create_student(db: Session, data: StudentCreate, *, access_token_hash: str | None = None) -> Student:
    values = data.model_dump()
    values["skills"] = normalize_skill_names(values["skills"])
    values["access_token_hash"] = access_token_hash
    student = Student(**values)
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
        if field == "skills":
            value = normalize_skill_names(value)
        setattr(student, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateStudentEmailError from exc
    db.refresh(student)
    return student


def merge_resume_profile(db: Session, student: Student, analysis: ResumeAnalysis) -> tuple[list[str], int]:
    """Merge only extracted skills and experience; never retain resume bytes or full text."""
    before_skills = {value.casefold() for value in (student.skills or [])}
    student.skills = normalize_skill_names(
        [*(student.skills or []), *(item.name for item in analysis.skills)]
    )
    added_skills = [value for value in student.skills if value.casefold() not in before_skills]

    before_experience = {value.casefold() for value in (student.experience or [])}
    merged_experience = list(student.experience or [])
    added_experience = 0
    for entry in analysis.experience:
        if entry.casefold() not in before_experience:
            merged_experience.append(entry)
            before_experience.add(entry.casefold())
            added_experience += 1
    student.experience = merged_experience
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(student)
    return added_skills, added_experience


def delete_student(db: Session, student: Student) -> None:
    db.delete(student)
    db.commit()
