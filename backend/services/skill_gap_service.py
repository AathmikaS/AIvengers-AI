"""Career-specific gap analysis using the shared catalog and matcher."""

from collections.abc import Mapping, Sequence
from typing import Any

from backend.schemas.skill_gap import (
    ExistingCareerSkill,
    MissingCareerSkill,
    SkillCoverage,
    SkillCoverageBreakdown,
    SkillGapResponse,
)
from backend.services.career_catalog import load_careers
from backend.services.profile_skill_matching import compare_skill_requirements, normalized_profile_skills


class UnknownCareerError(LookupError):
    """The selected career ID is absent from the configured catalog."""


def _coverage(matched_count: int, requirement_count: int) -> SkillCoverage:
    return SkillCoverage(
        matched=matched_count,
        total=requirement_count,
        ratio=matched_count / requirement_count if requirement_count else 0.0,
    )


def analyze_skill_gap(
    student_profile: Mapping[str, Sequence[str]],
    career_id: str,
    *,
    careers: Sequence[Mapping[str, Any]] | None = None,
) -> SkillGapResponse:
    """Compare a profile to one career's requirements and explain each gap."""
    catalog = list(careers) if careers is not None else load_careers()
    career = next((item for item in catalog if item["career_id"] == career_id), None)
    if career is None:
        raise UnknownCareerError(career_id)

    profile_skills = normalized_profile_skills(
        student_profile.get("skills", []), student_profile.get("experience", [])
    )
    required = compare_skill_requirements(career["required_skills"], profile_skills)
    preferred = compare_skill_requirements(career["preferred_skills"], profile_skills)

    missing_required = [
        MissingCareerSkill(
            name=name,
            requirement_type="required",
            priority="high",
            why_it_matters=career["skill_rationales"][name],
        )
        for name in required.missing
    ]
    missing_preferred = [
        MissingCareerSkill(
            name=name,
            requirement_type="preferred",
            priority="medium",
            why_it_matters=career["skill_rationales"][name],
        )
        for name in preferred.missing
    ]

    already_have: list[ExistingCareerSkill] = []
    all_requirements = list(dict.fromkeys([*career["required_skills"], *career["preferred_skills"]]))
    for name in all_requirements:
        applies_to = []
        if name in required.matched:
            applies_to.append("required")
        if name in preferred.matched:
            applies_to.append("preferred")
        if applies_to:
            already_have.append(ExistingCareerSkill(name=name, applies_to=applies_to))

    matched_total = len(required.matched) + len(preferred.matched)
    requirement_total = len(career["required_skills"]) + len(career["preferred_skills"])
    return SkillGapResponse(
        career_id=career["career_id"],
        career_title=career["title"],
        skills_already_have=already_have,
        missing_required_skills=missing_required,
        missing_preferred_skills=missing_preferred,
        coverage=SkillCoverageBreakdown(
            required=_coverage(len(required.matched), len(career["required_skills"])),
            preferred=_coverage(len(preferred.matched), len(career["preferred_skills"])),
            overall=_coverage(matched_total, requirement_total),
        ),
    )
