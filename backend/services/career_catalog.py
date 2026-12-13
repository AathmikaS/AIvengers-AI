"""Read-only career catalog and its lightweight validation."""

import json
from pathlib import Path
from typing import Any

from backend.config import PROJECT_ROOT


CATALOG_PATH = PROJECT_ROOT / "data" / "careers.json"


def load_careers(path: Path = CATALOG_PATH) -> list[dict[str, Any]]:
    """Load the explicit career dataset and reject incomplete entries."""
    with path.open(encoding="utf-8") as catalog_file:
        careers = json.load(catalog_file)
    required_fields = {
        "career_id", "title", "required_skills", "preferred_skills", "education_requirements",
        "interest_tags", "experience_keywords", "skill_rationales", "description",
    }
    if not isinstance(careers, list) or any(
        not isinstance(career, dict) or not required_fields.issubset(career)
        for career in careers
    ):
        raise ValueError("Career catalog contains an incomplete entry")
    for career in careers:
        expected_skills = set(career["required_skills"]) | set(career["preferred_skills"])
        if not expected_skills.issubset(career["skill_rationales"]):
            raise ValueError(f"Career {career['career_id']} is missing skill rationale text")
    return careers
