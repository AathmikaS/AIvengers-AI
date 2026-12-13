"""Service and route-handler integration across the student journey."""

from io import BytesIO
from types import SimpleNamespace

import pymupdf
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models import Base
from backend.routers import admissions, interviews, students
from backend.schemas.admission import AdmissionQuestion
from backend.schemas.interview import InterviewEvaluationRequest
from backend.schemas.student import StudentCreate
from backend.services import resume_storage
from backend.services.interview_service import get_interview_questions
from backend.services.student_service import create_student


class MemoryUpload:
    def __init__(self, content: bytes, filename: str, mime: str):
        self.content = BytesIO(content)
        self.filename = filename
        self.content_type = mime

    async def read(self, size: int = -1) -> bytes:
        return self.content.read(size)


def resume_pdf() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text(
        (72, 72),
        "Jordan Candidate\nSkills\nPython\nSQL\nMicrosoft Excel\nPower BI\n"
        "Experience\nCreated dashboards and reports using SQL and Python.\n",
    )
    content = document.tobytes()
    document.close()
    return content


def run_immediate(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value
    raise AssertionError("In-memory resume operation unexpectedly required an event loop")


def test_full_student_journey_api_handlers(monkeypatch, tmp_path) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    db = session_factory()
    monkeypatch.setattr(
        resume_storage,
        "settings",
        SimpleNamespace(resume_storage_dir=tmp_path / "private-resumes", resume_max_upload_bytes=1024 * 1024),
    )
    monkeypatch.setattr(
        admissions,
        "answer_admission_question",
        lambda question: {
            "answer": "I could not verify this in the approved admission documents.",
            "answer_mode": "unverified",
            "verified_from_documents": False,
            "sources": [],
            "message": "No relevant approved document is indexed.",
        },
    )

    try:
        student = create_student(
            db,
            StudentCreate(
                full_name="Jordan Candidate",
                email="jordan.integration@example.com",
                date_of_birth="2002-04-15",
                education_level="undergraduate",
                skills=[],
                experience=[],
                academic_results={
                    "studytime": 3,
                    "failures": 0,
                    "schoolsup": "no",
                    "famsup": "yes",
                    "paid": "no",
                    "activities": "yes",
                    "higher": "yes",
                    "internet": "yes",
                    "G1": 12,
                    "G2": 13,
                },
                interests=["data", "analytics", "visualization"],
            ),
        )
        student_id = student.student_id

        imported = run_immediate(
            students.import_student_resume(
                student_id,
                db,
                MemoryUpload(resume_pdf(), "resume.pdf", "application/pdf"),
            )
        )
        assert "Python" in imported.normalized_skills_added
        assert student.skills and student.experience

        overview = students.student_journey(student_id, db)
        assert overview.recommendations.recommendations
        assert overview.profile.status == "ready"

        selected = students.student_journey(
            student_id, db, career_id="data-analyst", available_hours_per_week=6
        )
        assert selected.skill_gap.career_id == "data-analyst"
        assert selected.learning_path.career_id == "data-analyst"
        assert selected.interview_questions.questions
        assert selected.performance.status == "available"

        answer = admissions.ask_admission_question(AdmissionQuestion(question="When do applications close?"))
        assert answer["answer_mode"] == "unverified"

        question = get_interview_questions("data-analyst").questions[0]
        evaluation = interviews.evaluate_answer(
            InterviewEvaluationRequest(
                career_id="data-analyst",
                question_id=question.question_id,
                answer="I would use SQL and Python, validate row counts, and explain the result.",
            )
        )
        assert evaluation.answer_mode == "local_fallback"
        assert evaluation.scores.relevance in range(1, 6)
    finally:
        db.close()
        engine.dispose()
