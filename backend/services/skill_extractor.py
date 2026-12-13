"""Alias-aware dictionary matching with source snippets."""

import re

from backend.schemas.resume import ExtractedSkill
from backend.services.skill_dictionary import SKILL_DICTIONARY, SkillDefinition


def _pattern(term: str, *, case_sensitive: bool = False) -> re.Pattern[str]:
    # Punctuation is part of a skill name (for example C++ or Node.js), and
    # adjoining letters/digits prevent substring hits such as Java in JavaScript.
    flags = 0 if case_sensitive else re.IGNORECASE
    left_boundary = r"(?<![\w/])"
    if term.casefold() == "js":
        left_boundary = r"(?<![\w./])"
    return re.compile(rf"{left_boundary}{re.escape(term)}(?!\w)", flags)


def _evidence(line: str, start: int, end: int, maximum: int = 240) -> str:
    """Return a compact excerpt from the same original line as the match."""
    if len(line) <= maximum:
        return line.strip()
    left = max(0, start - (maximum // 3))
    right = min(len(line), left + maximum)
    if right - left < maximum:
        left = max(0, right - maximum)
    excerpt = line[left:right].strip()
    return ("…" if left else "") + excerpt + ("…" if right < len(line) else "")


def _matches_definition(text: str, definition: SkillDefinition) -> list[str]:
    snippets: list[str] = []
    for line in text.splitlines():
        excerpts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", line)
        for excerpt in excerpts:
            for term in definition.terms:
                # Single-letter C and abbreviations with common-word ambiguity are
                # only accepted in uppercase to avoid matching ordinary prose.
                case_sensitive = definition.name == "C" or term in {"TS", "TF", "DL", "ML"}
                match = _pattern(term, case_sensitive=case_sensitive).search(excerpt)
                if match:
                    snippet = _evidence(excerpt, match.start(), match.end())
                    if snippet not in snippets:
                        snippets.append(snippet)
                    break
    return snippets


def extract_skills(text: str) -> list[ExtractedSkill]:
    """Return one canonical skill per dictionary entry with line-level evidence."""
    extracted = []
    for definition in SKILL_DICTIONARY:
        evidence = _matches_definition(text, definition)
        if evidence:
            extracted.append(
                ExtractedSkill(name=definition.name, category=definition.category, evidence=evidence)
            )
    return extracted


def normalize_skill_names(values: list[str]) -> list[str]:
    """Canonicalize known aliases while retaining unknown user-provided skills."""
    normalized: list[str] = []
    seen: set[str] = set()
    for value in values:
        matches = extract_skills(value)
        names = [match.name for match in matches] or [" ".join(value.split())]
        for name in names:
            key = name.casefold()
            if key not in seen:
                normalized.append(name)
                seen.add(key)
    return normalized
