"""Resume upload and analysis endpoint."""

from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.schemas.resume import ResumeAnalysis
from backend.services.resume_errors import ResumeInputError, ScannedPdfError
from backend.services.resume_service import analyze_upload


router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/analyze", response_model=ResumeAnalysis)
async def analyze_resume(file: UploadFile = File(...)) -> ResumeAnalysis:
    """Analyze a PDF or DOCX resume without retaining its source file."""
    try:
        return await analyze_upload(file)
    except ScannedPdfError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ResumeInputError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
