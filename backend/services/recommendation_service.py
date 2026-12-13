"""Explainable, deterministic career compatibility ranking."""

import re
from collections.abc import Mapping, Sequence
from typing import Any

from backend.schemas.recommendation import (
    CareerRecommendation,
    RecommendationResponse,
    RecommendationWeights,
)
from backend.services.career_catalog import load_careers
from backend.services.profile_skill_matching import compare_skill_requirements, normalized_profile_skills


EDUCATION_LEVELS = {
    "secondary": 1,
    "high school": 1,
    "diploma": 2,
    "associate": 3,
    "undergraduate": 4,
    "bachelor": 4,
    "bachelor's": 4,
    "postgraduate": 5,
    "master": 5,
    "master's": 5,
    "doctorate": 6,
    "phd": 6,
}
TOKEN_PATTERN = re.compile(r"[a-z0-9+#]+", re.IGNORECASE)


def _tokens(values: Sequence[str]) -> set[str]:
    return {token.casefold() for value in values for token in TOKEN_PATTERN.findall(value)}


def _interest_similarity(student_interests: Sequence[str], career_interests: Sequence[str]) -> float:
    student_tokens = _tokens(student_interests)
    career_tokens = _tokens(career_interests)
    union = student_tokens | career_tokens
    return len(student_tokens & career_tokens) / len(union) if union else 0.0


def _education_match(student_level: str, minimum_level: str) -> float:
    student_rank = EDUCATION_LEVELS.get(student_level.strip().casefold(), 0)
    minimum_rank = EDUCATION_LEVELS.get(minimum_level.strip().casefold(), 0)
    return float(student_rank >= minimum_rank and student_rank > 0 and minimum_rank > 0)


def _experience_match(experience: Sequence[str], keywords: Sequence[str]) -> tuple[float, list[str]]:
    joined = "\n".join(experience).casefold()
    matched = [keyword for keyword in keywords if keyword.casefold() in joined]
    return (len(matched) / len(keywords) if keywords else 0.0, matched)


def recommend_careers(
    profile: Mapping[str, Any],
    *,
    careers: Sequence[Mapping[str, Any]] | None = None,
    weights: RecommendationWeights | None = None,
    student_id: int = 0,
    limit: int = 3,
) -> RecommendationResponse:
    """Rank by weighted profile evidence and return at most the requested count."""
    weights = weights or RecommendationWeights()
    catalog = list(careers) if careers is not None else load_careers()
    skills = normalized_profile_skills(profile.get("skills", []), profile.get("experience", []))
    interests = profile.get("interests", [])
    education = str(profile.get("education_level", ""))

    if not skills:
        return RecommendationResponse(
            student_id=student_id,
            recommendations=[],
            message="Add at least one recognizable skill or experience detail to receive career matches.",
        )

    weight_values = weights.model_dump()
    weight_total = sum(weight_values.values())
    if weight_total <= 0:
        raise ValueError("At least one recommendation weight must be greater than zero")

    ranked: list[tuple[float, str, CareerRecommendation]] = []
    for career in catalog:
        required_result = compare_skill_requirements(career["required_skills"], skills)
        preferred_result = compare_skill_requirements(career["preferred_skills"], skills)
        required_coverage = required_result.ratio
        matched_required = list(required_result.matched)
        missing_required = list(required_result.missing)
        preferred_coverage = preferred_result.ratio
        matched_preferred = list(preferred_result.matched)
        interest_score = _interest_similarity(interests, career["interest_tags"])
        minimum_education = career["education_requirements"]["minimum_level"]
        education_score = _education_match(education, minimum_education)
        experience_score, matched_experience = _experience_match(
            profile.get("experience", []), career["experience_keywords"]
        )
        components = {
            "required_skills": required_coverage,
            "preferred_skills": preferred_coverage,
            "interests": interest_score,
            "education": education_score,
            "experience": experience_score,
        }
        score = sum(weight_values[key] * value for key, value in components.items()) / weight_total

        # Education alone is not evidence of career fit. Avoid listing every role
        # for otherwise unrelated profiles.
        has_relevant_evidence = bool(
            matched_required or matched_preferred or interest_score > 0 or matched_experience
        )
        if not has_relevant_evidence:
            continue

        explanation = [
            f"Required skills: {len(matched_required)} of {len(career['required_skills'])} matched.",
            f"Preferred skills: {len(matched_preferred)} of {len(career['preferred_skills'])} matched.",
            f"Interest similarity: {interest_score:.0%} by shared catalog/profile terms.",
            "Education requirement met." if education_score else "Education requirement not met or not recognized.",
        ]
        if matched_experience:
            explanation.append("Experience mentions: " + ", ".join(matched_experience) + ".")
        if missing_required:
            explanation.append("Skills to develop: " + ", ".join(missing_required) + ".")
        result = CareerRecommendation(
            career_id=career["career_id"],
            title=career["title"],
            description=career["description"],
            education_requirement=f"Minimum education: {minimum_education}",
            compatibility_score=round(score, 4),
            required_skill_coverage=round(required_coverage, 4),
            matched_required_skills=matched_required,
            missing_required_skills=missing_required,
            preferred_skill_coverage=round(preferred_coverage, 4),
            matched_preferred_skills=matched_preferred,
            interest_similarity=round(interest_score, 4),
            education_match=education_score,
            experience_relevance=round(experience_score, 4),
            matched_experience_terms=matched_experience,
            explanation=explanation,
        )
        ranked.append((score, career["title"].casefold(), result))

    ranked.sort(key=lambda item: (-item[0], item[1]))
    recommendations = [item[2] for item in ranked[:max(0, limit)]]
    message = None if recommendations else "No careers matched the supplied skills, interests, or experience."
    return RecommendationResponse(student_id=student_id, recommendations=recommendations, message=message)


def baseline_rank(
    profile: Mapping[str, Any], *, careers: Sequence[Mapping[str, Any]] | None = None, limit: int = 3
) -> list[str]:
    """Unweighted skill-overlap baseline used only to compare ranking quality."""
    catalog = list(careers) if careers is not None else load_careers()
    skills = normalized_profile_skills(profile.get("skills", []), profile.get("experience", []))
    ranked = []
    for career in catalog:
        career_skills = career["required_skills"] + career["preferred_skills"]
        overlap = sum(skill.casefold() in skills for skill in career_skills)
        score = overlap / len(career_skills) if career_skills else 0.0
        ranked.append((score, career["title"].casefold(), career["career_id"]))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    return [career_id for score, _, career_id in ranked[:max(0, limit)] if score > 0]
