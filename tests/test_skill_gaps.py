"""Skill-gap service, endpoint contract, and manually labeled evaluation tests."""

import json
from pathlib import Path

import pytest
from fastapi import HTTPException

from backend.main import app
from backend.routers.skill_gaps import analyze_profile_skill_gap
from backend.schemas.skill_gap import SkillGapRequest
from backend.services.skill_gap_service import UnknownCareerError, analyze_skill_gap


FIXTURE = Path(__file__).parent / "fixtures" / "skill_gap_examples.json"


@pytest.fixture(scope="module")
def labeled_examples():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_complete_match_has_no_gaps_and_full_coverage() -> None:
    result = analyze_skill_gap(
        {
            "skills": ["Python", "Machine Learning", "SQL", "TensorFlow", "PyTorch", "Deep Learning", "Data Science"],
            "experience": [],
        },
        "ai-engineer",
    )
    assert result.missing_required_skills == []
    assert result.missing_preferred_skills == []
    assert result.coverage.required.ratio == 1.0
    assert result.coverage.preferred.ratio == 1.0
    assert result.coverage.overall.model_dump() == {"matched": 7, "total": 7, "ratio": 1.0}


def test_partial_match_normalizes_aliases_and_prioritizes_gaps() -> None:
    result = analyze_skill_gap(
        {"skills": ["HTML", "JS", "React"], "experience": []},
        "web-developer",
    )
    assert [skill.name for skill in result.skills_already_have] == ["HTML", "JavaScript", "React"]
    assert [(skill.name, skill.priority) for skill in result.missing_required_skills] == [("CSS", "high")]
    assert [(skill.name, skill.priority) for skill in result.missing_preferred_skills] == [
        ("Node.js", "medium"), ("TypeScript", "medium"), ("Git", "medium")
    ]
    assert all(skill.why_it_matters for skill in result.missing_required_skills + result.missing_preferred_skills)
    assert result.coverage.required.matched == 2
    assert result.coverage.required.total == 3
    assert result.coverage.required.ratio == pytest.approx(2 / 3)
    assert result.coverage.preferred.model_dump() == {"matched": 1, "total": 4, "ratio": 0.25}
    assert result.coverage.overall.matched == 3
    assert result.coverage.overall.total == 7
    assert result.coverage.overall.ratio == pytest.approx(3 / 7)


def test_empty_profile_reports_all_requirements_as_gaps() -> None:
    result = analyze_skill_gap({"skills": [], "experience": []}, "data-analyst")
    assert result.skills_already_have == []
    assert len(result.missing_required_skills) == 3
    assert len(result.missing_preferred_skills) == 4
    assert result.coverage.overall.ratio == 0.0


def test_skills_mentioned_in_experience_are_counted() -> None:
    result = analyze_skill_gap(
        {"skills": [], "experience": ["Used JS and React to build a website with HTML and CSS"]},
        "web-developer",
    )
    assert result.coverage.required.ratio == 1.0
    assert {item.name for item in result.skills_already_have} == {"HTML", "CSS", "JavaScript", "React"}


def test_unknown_career_is_reported_and_endpoint_maps_to_404() -> None:
    with pytest.raises(UnknownCareerError):
        analyze_skill_gap({"skills": ["Python"]}, "not-a-career")
    request = SkillGapRequest(career_id="not-a-career", student_profile={"skills": ["Python"]})
    with pytest.raises(HTTPException) as error:
        analyze_profile_skill_gap(request)
    assert error.value.status_code == 404


def test_manual_gap_labels_precision_recall_f1(labeled_examples) -> None:
    true_positive = false_positive = false_negative = 0
    for example in labeled_examples:
        result = analyze_skill_gap(example["student_profile"], example["career_id"])
        predicted = {skill.name for skill in result.missing_required_skills + result.missing_preferred_skills}
        expected = set(example["expected_missing"])
        true_positive += len(predicted & expected)
        false_positive += len(predicted - expected)
        false_negative += len(expected - predicted)

    precision = true_positive / (true_positive + false_positive)
    recall = true_positive / (true_positive + false_negative)
    f1 = 2 * precision * recall / (precision + recall)
    assert (true_positive, false_positive, false_negative) == (13, 0, 0)
    assert precision == recall == f1 == 1.0


def test_skill_gap_endpoint_is_registered() -> None:
    assert "post" in app.openapi()["paths"]["/skill-gaps/analyze"]
