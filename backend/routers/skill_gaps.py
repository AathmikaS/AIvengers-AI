"""Skill-gap analysis API endpoint."""

from fastapi import APIRouter, HTTPException

from backend.schemas.skill_gap import SkillGapRequest, SkillGapResponse
from backend.services.skill_gap_service import UnknownCareerError, analyze_skill_gap


router = APIRouter(prefix="/skill-gaps", tags=["skill-gap analysis"])


@router.post("/analyze", response_model=SkillGapResponse)
def analyze_profile_skill_gap(request: SkillGapRequest) -> SkillGapResponse:
    """Compare a supplied student skill profile with one catalog career."""
    try:
        return analyze_skill_gap(request.student_profile.model_dump(), request.career_id)
    except UnknownCareerError:
        raise HTTPException(status_code=404, detail="Career not found") from None
