"""Learning roadmap generation, resource provenance, and review checks."""

import json
import math
from pathlib import Path

import pytest
from fastapi import HTTPException

from backend.main import app
from backend.routers.learning_paths import create_learning_path
from backend.schemas.learning_path import LearningPathRequest
from backend.services.learning_path_service import generate_learning_path
from backend.services.skill_gap_service import UnknownCareerError


ROOT = Path(__file__).resolve().parents[1]


def all_steps(path):
    return [step for stage in path.stages for step in stage.steps]


def test_prerequisites_are_ordered_and_stages_advance() -> None:
    profile = {
        "skills": ["SQL"],
        "education_level": "undergraduate",
        "interests": ["AI"],
        "experience": [],
    }
    path = generate_learning_path(profile, "ai-engineer", 10)
    names = [step.skill for step in all_steps(path)]
    assert names.index("Python") < names.index("Machine Learning")
    assert names.index("Machine Learning") < names.index("TensorFlow")
    assert names.index("Machine Learning") < names.index("PyTorch")
    assert names.index("Machine Learning") < names.index("Deep Learning")
    stages = {step.skill: stage.name for stage in path.stages for step in stage.steps}
    assert stages["Python"] == "beginner"
    assert stages["Machine Learning"] == "intermediate"
    assert stages["TensorFlow"] == "advanced"


def test_hours_per_week_drive_approximate_timeline() -> None:
    profile = {"skills": ["HTML", "CSS", "JavaScript"], "experience": []}
    path = generate_learning_path(profile, "web-developer", 6)
    assert path.total_estimated_study_hours == sum(step.estimated_study_hours for step in all_steps(path))
    assert path.estimated_duration_weeks == sum(
        math.ceil(stage.estimated_study_hours / 6) if stage.estimated_study_hours else 0
        for stage in path.stages
    )
    assert path.time_estimates_are_approximate is True
    assert all(step.estimated_effort_is_approximate for step in all_steps(path))


def test_missing_resource_is_explicit_and_does_not_create_a_url() -> None:
    profile = {"skills": ["SQL", "Python", "Data Analysis"], "experience": []}
    path = generate_learning_path(profile, "data-analyst", 8)
    statistics = next(step for step in all_steps(path) if step.skill == "Statistics")
    assert statistics.resource_status == "not_curated"
    assert statistics.resources == []
    assert statistics.learning_objectives
    assert statistics.suggested_project_exercises


def test_empty_skill_gaps_returns_empty_stages_with_zero_effort() -> None:
    all_web_skills = ["HTML", "CSS", "JavaScript", "React", "Node.js", "TypeScript", "Git"]
    path = generate_learning_path({"skills": all_web_skills, "experience": []}, "web-developer", 5)
    assert all(not stage.steps for stage in path.stages)
    assert path.total_estimated_study_hours == 0
    assert path.estimated_duration_weeks == 0
    assert path.message == "No missing career skills were identified."


def test_unknown_career_maps_to_404() -> None:
    request = LearningPathRequest(
        career_id="unknown", student_profile={"skills": ["Python"]}, available_hours_per_week=5
    )
    with pytest.raises(HTTPException) as error:
        create_learning_path(request)
    assert error.value.status_code == 404
    with pytest.raises(UnknownCareerError):
        generate_learning_path({"skills": []}, "unknown", 5)


@pytest.mark.parametrize("hours", [0, 169])
def test_study_hours_are_bounded(hours: int) -> None:
    with pytest.raises(ValueError):
        LearningPathRequest(career_id="web-developer", student_profile={}, available_hours_per_week=hours)


def test_curated_urls_are_https_verified_and_plans_have_real_links() -> None:
    catalog = json.loads((ROOT / "data" / "learning_path_catalog.json").read_text(encoding="utf-8"))
    for entry in catalog["skills"].values():
        for resource in entry["resources"]:
            assert resource["url"].startswith("https://")
            assert resource["title"] and resource["provider"] and resource["verified_on"]
    path = generate_learning_path({"skills": ["HTML", "CSS", "JavaScript"]}, "web-developer", 5)
    assert all(resource.url.scheme == "https" for step in all_steps(path) for resource in step.resources)


def test_sample_roadmaps_meet_documented_machine_checkable_rubric() -> None:
    # Human rubric: every gap appears once; dependencies order correctly; every
    # step has actionable content; time math is consistent; URLs are curated.
    fixtures = [
        ("ai-engineer", {"skills": ["SQL"], "experience": []}),
        ("data-analyst", {"skills": ["SQL", "Python", "Data Analysis"], "experience": []}),
    ]
    for career_id, profile in fixtures:
        path = generate_learning_path(profile, career_id, 8)
        steps = all_steps(path)
        assert len({step.skill for step in steps}) == len(steps)
        assert all(step.learning_objectives and step.suggested_project_exercises for step in steps)
        assert all(
            step.resource_status == ("curated" if step.resources else "not_curated") for step in steps
        )
        assert sum(stage.estimated_study_hours for stage in path.stages) == path.total_estimated_study_hours
        assert path.estimated_duration_weeks == sum(stage.estimated_weeks for stage in path.stages)
    assert "human-review rubric" in (ROOT / "docs" / "learning-roadmap-review-rubric.md").read_text().lower()


def test_learning_path_endpoint_is_registered() -> None:
    assert "post" in app.openapi()["paths"]["/learning-paths/generate"]
