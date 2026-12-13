"""Generate prerequisite-ordered roadmaps from recommendations and skill gaps."""

import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from backend.config import PROJECT_ROOT
from backend.schemas.learning_path import (
    LearningPathResponse,
    LearningResource,
    LearningStage,
    LearningStep,
)
from backend.services.career_catalog import load_careers
from backend.services.recommendation_service import recommend_careers
from backend.services.skill_gap_service import UnknownCareerError, analyze_skill_gap


LEARNING_CATALOG_PATH = PROJECT_ROOT / "data" / "learning_path_catalog.json"
PREREQUISITES_PATH = PROJECT_ROOT / "data" / "skill_prerequisites.json"
STAGES = ("beginner", "intermediate", "advanced")


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def _ordered_gaps(
    steps: Sequence[Any], prerequisites: Mapping[str, Sequence[str]]
) -> list[Any]:
    """Stable topological order; prerequisite edges only constrain skills in this path."""
    by_key = {item.name.casefold(): item for item in steps}
    position = {item.name.casefold(): index for index, item in enumerate(steps)}
    dependencies = {
        key: {prerequisite.casefold() for prerequisite in prerequisites.get(item.name, ()) if prerequisite.casefold() in by_key}
        for key, item in by_key.items()
    }
    ordered: list[Any] = []
    remaining = set(by_key)
    while remaining:
        ready = sorted(
            (key for key in remaining if not (dependencies[key] & remaining)),
            key=position.__getitem__,
        )
        if not ready:
            raise ValueError("Skill prerequisite catalog contains a cycle")
        for key in ready:
            ordered.append(by_key[key])
            remaining.remove(key)
    return ordered


def _base_content(skill: str, career: Mapping[str, Any], catalog: Mapping[str, Any]) -> dict[str, Any]:
    content = catalog["skills"].get(skill)
    if content:
        return content
    rationale = career["skill_rationales"][skill]
    return {
        "stage": catalog.get("default_stage", "intermediate"),
        "estimated_hours": catalog.get("default_estimated_hours", 8),
        "learning_objectives": [
            f"Explain the core concepts of {skill} and how they support {career['title']} work.",
            f"Apply {skill} to a small task related to: {rationale}",
        ],
        "project_exercises": [
            f"Create a small {career['title']} project exercise demonstrating {skill}; include evidence for: {rationale}"
        ],
        "resources": [],
    }


def generate_learning_path(
    student_profile: Mapping[str, Any],
    career_id: str,
    available_hours_per_week: int,
    *,
    careers: Sequence[Mapping[str, Any]] | None = None,
    learning_catalog: Mapping[str, Any] | None = None,
    prerequisites: Mapping[str, Sequence[str]] | None = None,
) -> LearningPathResponse:
    """Compose roadmap content from the shared recommender, gap analyzer and local catalogs."""
    if not 1 <= available_hours_per_week <= 168:
        raise ValueError("available_hours_per_week must be between 1 and 168")
    career_list = list(careers) if careers is not None else load_careers()
    gaps = analyze_skill_gap(student_profile, career_id, careers=career_list)
    career = next(item for item in career_list if item["career_id"] == career_id)

    ranking = recommend_careers(student_profile, careers=career_list, limit=len(career_list))
    selected_recommendation = next(
        (item for item in ranking.recommendations if item.career_id == career_id), None
    )
    resource_catalog = dict(learning_catalog or _read_json(LEARNING_CATALOG_PATH))
    prerequisite_catalog = dict(prerequisites or _read_json(PREREQUISITES_PATH))
    gap_steps = [*gaps.missing_required_skills, *gaps.missing_preferred_skills]
    ordered = _ordered_gaps(gap_steps, prerequisite_catalog)

    stage_by_skill: dict[str, str] = {}
    content_by_skill: dict[str, dict[str, Any]] = {}
    for gap in ordered:
        content = _base_content(gap.name, career, resource_catalog)
        base_stage = content.get("stage", resource_catalog.get("default_stage", "intermediate"))
        if base_stage not in STAGES:
            raise ValueError(f"Unknown learning stage {base_stage!r} for skill {gap.name}")
        rank = STAGES.index(base_stage)
        for prerequisite in prerequisite_catalog.get(gap.name, ()):
            prerequisite_stage = stage_by_skill.get(prerequisite.casefold())
            if prerequisite_stage:
                rank = max(rank, STAGES.index(prerequisite_stage) + 1)
        stage_by_skill[gap.name.casefold()] = STAGES[min(rank, len(STAGES) - 1)]
        content_by_skill[gap.name.casefold()] = content

    stages: list[LearningStage] = []
    for stage_name in STAGES:
        stage_steps = []
        for gap in ordered:
            if stage_by_skill[gap.name.casefold()] != stage_name:
                continue
            content = content_by_skill[gap.name.casefold()]
            resources = [LearningResource(**resource) for resource in content.get("resources", [])]
            stage_steps.append(
                LearningStep(
                    skill=gap.name,
                    requirement_type=gap.requirement_type,
                    priority=gap.priority,
                    prerequisites=list(prerequisite_catalog.get(gap.name, ())),
                    learning_objectives=content["learning_objectives"],
                    estimated_study_hours=content.get(
                        "estimated_hours", resource_catalog.get("default_estimated_hours", 8)
                    ),
                    suggested_project_exercises=content["project_exercises"],
                    resources=resources,
                    resource_status="curated" if resources else "not_curated",
                )
            )
        hours = sum(step.estimated_study_hours for step in stage_steps)
        stages.append(
            LearningStage(
                name=stage_name,
                steps=stage_steps,
                estimated_study_hours=hours,
                estimated_weeks=math.ceil(hours / available_hours_per_week) if hours else 0,
            )
        )

    total_hours = sum(stage.estimated_study_hours for stage in stages)
    total_weeks = sum(stage.estimated_weeks for stage in stages)
    return LearningPathResponse(
        career_id=career_id,
        career_title=career["title"],
        compatibility_score=(
            selected_recommendation.compatibility_score if selected_recommendation else None
        ),
        available_hours_per_week=available_hours_per_week,
        total_estimated_study_hours=total_hours,
        estimated_duration_weeks=total_weeks,
        stages=stages,
        message="No missing career skills were identified." if not gap_steps else None,
    )
