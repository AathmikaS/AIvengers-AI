"""Student database and API behavior tests."""

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.main import app
from backend.models import Base
from backend.models.student import Student
from backend.schemas.student import StudentCreate, StudentUpdate
from backend.routers.students import (
    create_student as create_student_route,
    delete_student as delete_student_route,
    list_students as list_students_route,
    read_student as read_student_route,
    replace_student as replace_student_route,
)
from backend.services.student_service import (
    DuplicateStudentEmailError,
    create_student,
    get_student,
)


@pytest.fixture
def test_engine(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'students.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    factory = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()


def student_payload(email: str = "sam@example.com") -> dict:
    return {
        "full_name": "Sam Student",
        "email": email,
        "date_of_birth": "2005-04-12",
        "education_level": "secondary",
        "academic_results": {"mathematics": "A", "average": 88.5},
        "interests": ["robotics", "design"],
    }


def test_student_service_creates_and_reads_student(db_session) -> None:
    created = create_student(db_session, StudentCreate(**student_payload()))
    found = get_student(db_session, created.student_id)

    assert found is not None
    assert found.email == "sam@example.com"
    assert found.academic_results["average"] == 88.5


def test_student_service_rejects_duplicate_email(db_session) -> None:
    create_student(db_session, StudentCreate(**student_payload()))

    with pytest.raises(DuplicateStudentEmailError):
        create_student(db_session, StudentCreate(**student_payload()))


def test_student_api_crud_flow(db_session) -> None:
    created = create_student_route(StudentCreate(**student_payload()), db_session)
    student_id = created.student_id
    assert len(list_students_route(db_session)) == 1
    assert read_student_route(student_id, db_session).full_name == "Sam Student"

    updated_payload = student_payload("sam.updated@example.com")
    updated_payload["full_name"] = "Sam Updated"
    updated = replace_student_route(student_id, StudentUpdate(**updated_payload), db_session)
    assert updated.full_name == "Sam Updated"

    deleted = delete_student_route(student_id, db_session)
    assert deleted.status_code == 204
    with pytest.raises(HTTPException) as missing:
        read_student_route(student_id, db_session)
    assert missing.value.status_code == 404


def test_student_api_duplicate_email_on_create_and_update(db_session) -> None:
    first = create_student_route(StudentCreate(**student_payload()), db_session)
    second = create_student_route(StudentCreate(**student_payload("other@example.com")), db_session)
    with pytest.raises(HTTPException) as duplicate:
        create_student_route(StudentCreate(**student_payload()), db_session)
    assert duplicate.value.status_code == 409
    with pytest.raises(HTTPException) as conflict:
        replace_student_route(second.student_id, StudentUpdate(**student_payload()), db_session)
    assert conflict.value.status_code == 409


def test_student_api_missing_record_returns_404(db_session) -> None:
    with pytest.raises(HTTPException) as missing_get:
        read_student_route(999, db_session)
    with pytest.raises(HTTPException) as missing_put:
        replace_student_route(999, StudentUpdate(**student_payload()), db_session)
    with pytest.raises(HTTPException) as missing_delete:
        delete_student_route(999, db_session)
    assert [error.value.status_code for error in (missing_get, missing_put, missing_delete)] == [404, 404, 404]


@pytest.mark.parametrize("changes", [
    {"email": "not-an-email"},
    {"full_name": "  "},
    {"education_level": ""},
    {"date_of_birth": "2999-01-01"},
    {"interests": [""]},
    {"academic_results": []},
])
def test_student_api_rejects_invalid_input(changes: dict) -> None:
    payload = student_payload()
    payload.update(changes)
    with pytest.raises(ValueError):
        StudentCreate(**payload)


def test_student_model_does_not_capture_unneeded_personal_data() -> None:
    assert set(Student.__table__.columns.keys()) == {
        "student_id", "full_name", "email", "date_of_birth", "education_level",
        "skills", "experience", "academic_results", "interests",
    }


def test_student_api_registers_required_endpoints() -> None:
    paths = app.openapi()["paths"]
    assert set(paths["/students"]) == {"get", "post"}
    assert set(paths["/students/{student_id}"]) == {"get", "put", "delete"}
