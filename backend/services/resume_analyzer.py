"""Deterministic extraction of candidate details from resume text."""

import re

from backend.schemas.resume import ResumeAnalysis
from backend.services.skill_extractor import extract_skills


SECTION_HEADINGS = {
    "education": ("education", "academic background", "qualifications"),
    "experience": ("experience", "work experience", "employment", "work history"),
    "projects": ("projects", "personal projects", "academic projects"),
}
OTHER_HEADINGS = {
    "summary", "professional summary", "profile", "career objective", "objective",
    "certifications", "certificates", "awards", "languages", "references", "interests",
}
def _heading(line: str) -> str | None:
    normalized = re.sub(r"[^a-z ]", "", line.lower()).strip()
    for section, names in SECTION_HEADINGS.items():
        if normalized in names:
            return section
    if normalized in {"skills", "technical skills", "core skills", "competencies"}:
        return "skills"
    return None


def analyze_resume_text(text: str) -> ResumeAnalysis:
    """Extract recognizable fields and section lines without generating content."""
    sections: dict[str, list[str]] = {"education": [], "experience": [], "projects": [], "skills": []}
    current: str | None = None
    lines = [line.strip(" \t•-*\u2022") for line in text.splitlines()]
    for line in lines:
        if not line:
            continue
        detected_heading = _heading(line)
        normalized_heading = re.sub(r"[^a-z ]", "", line.lower()).strip()
        if detected_heading:
            current = detected_heading
        elif normalized_heading in OTHER_HEADINGS:
            current = None
        elif current:
            sections[current].append(line)

    name_match = re.search(r"(?im)^\s*(?:name|candidate)\s*:\s*(.+?)\s*$", text)
    email_match = re.search(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", text)
    return ResumeAnalysis(
        candidate_name=name_match.group(1).strip() if name_match else None,
        email=email_match.group(0) if email_match else None,
        skills=extract_skills(text),
        education=sections["education"],
        experience=sections["experience"],
        projects=sections["projects"],
    )
