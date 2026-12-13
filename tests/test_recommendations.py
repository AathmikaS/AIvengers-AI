"""Career ranking behavior, baseline comparison, and review-set evaluation."""

import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.main import app
from backend.services.career_catalog import load_careers
from backend.services.recommendation_service import baseline_rank, recommend_careers
from backend.services.student_service import create_student
from backend.services.schema_migrations import migrate_student_profile_fields
from backend.schemas.student import StudentCreate
from backend.models import Base


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "career_recommendation_profiles.json"


@pytest.fixture
def db_session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture(scope="module")
def reviewed_profiles():
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def test_catalog_includes_requested_career_roles() -> None:
    titles = {career["title"] for career in load_careers()}
    assert titles == {
        "AI Engineer", "Data Analyst", "Software Engineer", "Web Developer",
        "Cybersecurity Analyst", "Cloud Engineer",
    }


def test_phase_two_sqlite_student_table_gets_profile_fields(tmp_path) -> None:
    from sqlalchemy import inspect, text

    engine = create_engine(f"sqlite:///{tmp_path / 'phase2.db'}")
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE students (student_id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, "
            "email TEXT NOT NULL, date_of_birth DATE NOT NULL, education_level TEXT NOT NULL, "
            "academic_results JSON NOT NULL, interests JSON NOT NULL)"
        ))
    migrate_student_profile_fields(engine)
    columns = {column["name"] for column in inspect(engine).get_columns("students")}
    assert {"skills", "experience", "access_token_hash"}.issubset(columns)
    engine.dispose()


def test_profile_aliases_are_normalized_when_student_is_saved(db_session) -> None:
    data = StudentCreate(
        full_name="Career Candidate",
        email="career.candidate@example.com",
        date_of_birth="2001-01-01",
        education_level="undergraduate",
        skills=["JS", "JavaScript", "Postgres", "custom skill"],
        interests=["web"],
        experience=["Built a website"],
    )
    student = create_student(db_session, data)
    assert student.skills == ["JavaScript", "PostgreSQL", "custom skill"]


def test_reviewed_profiles_get_expected_top_recommendation(reviewed_profiles) -> None:
    for case in reviewed_profiles:
        result = recommend_careers(case["profile"], student_id=7)
        assert result.recommendations
        assert result.recommendations[0].career_id == case["relevant_career_ids"][0], case["human_review_note"]
        assert len(result.recommendations) <= 3
        assert "not a probability" in result.score_label.lower()
        assert result.recommendations[0].explanation


def test_recommendations_expose_separate_coverage_components(reviewed_profiles) -> None:
    result = recommend_careers(reviewed_profiles[2]["profile"])
    top = result.recommendations[0]
    assert top.career_id == "data-analyst"
    assert top.required_skill_coverage == 1.0
    assert top.preferred_skill_coverage == 0.75
    assert top.interest_similarity > 0
    assert top.education_match == 1.0
    assert "3 of 3" in top.explanation[0]
    assert "3 of 4" in top.explanation[1]


def test_no_skills_and_no_matching_career_are_handled() -> None:
    empty = recommend_careers({"skills": [], "education_level": "undergraduate", "interests": [], "experience": []})
    assert empty.recommendations == []
    assert "at least one recognizable skill" in empty.message

    unmatched = recommend_careers(
        {"skills": ["unlisted niche skill"], "education_level": "undergraduate", "interests": [], "experience": []}
    )
    assert unmatched.recommendations == []
    assert "No careers matched" in unmatched.message


def test_experience_can_supply_normalized_skills() -> None:
    result = recommend_careers(
        {
            "skills": [],
            "education_level": "undergraduate",
            "interests": [],
            "experience": ["Trained a machine learning model in Python"],
        }
    )
    assert result.recommendations[0].career_id == "ai-engineer"


def test_precision_at_three_against_simple_skill_overlap_baseline(reviewed_profiles) -> None:
    careers = load_careers()
    engine_hits = baseline_hits = relevant_count = 0
    for case in reviewed_profiles:
        relevant = set(case["relevant_career_ids"])
        actual_top3 = [item.career_id for item in recommend_careers(case["profile"], careers=careers).recommendations[:3]]
        simple_top3 = baseline_rank(case["profile"], careers=careers, limit=3)
        engine_hits += len(set(actual_top3) & relevant)
        baseline_hits += len(set(simple_top3) & relevant)
        relevant_count += len(relevant)

    # P@3 uses a fixed denominator of three per reviewed profile, including short lists.
    precision_at_3 = engine_hits / (len(reviewed_profiles) * 3)
    baseline_precision_at_3 = baseline_hits / (len(reviewed_profiles) * 3)
    recall_at_3 = engine_hits / relevant_count
    assert engine_hits == 3
    assert baseline_hits == 2
    assert precision_at_3 == pytest.approx(1 / 3)
    assert baseline_precision_at_3 == pytest.approx(2 / 9)
    assert recall_at_3 == 1.0


def test_recommendation_endpoint_is_registered() -> None:
    assert "get" in app.openapi()["paths"]["/students/{student_id}/recommendations"]
