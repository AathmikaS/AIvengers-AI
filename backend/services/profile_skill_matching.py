"""Shared profile skill normalization and career requirement comparison."""

from collections.abc import Sequence
from dataclasses import dataclass

from backend.services.skill_extractor import extract_skills, normalize_skill_names


@dataclass(frozen=True)
class SkillCoverage:
    matched: tuple[str, ...]
    missing: tuple[str, ...]
    ratio: float


def normalized_profile_skills(skills: Sequence[str], experience: Sequence[str] = ()) -> set[str]:
    """Canonicalize explicit skills and dictionary skills found in experience."""
    explicit = normalize_skill_names(list(skills))
    inferred = [skill.name for skill in extract_skills("\n".join(experience))]
    return {skill.casefold() for skill in normalize_skill_names(explicit + inferred)}


def compare_skill_requirements(requirements: Sequence[str], profile_skills: set[str]) -> SkillCoverage:
    """Match catalog requirements by normalized canonical name, preserving catalog order."""
    matched = tuple(skill for skill in requirements if skill.casefold() in profile_skills)
    missing = tuple(skill for skill in requirements if skill.casefold() not in profile_skills)
    ratio = len(matched) / len(requirements) if requirements else 0.0
    return SkillCoverage(matched=matched, missing=missing, ratio=ratio)
