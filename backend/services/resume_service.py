"""Orchestrate secure resume upload, extraction, and cleanup."""

from fastapi import UploadFile

from backend.schemas.resume import ResumeAnalysis
from backend.services.resume_analyzer import analyze_resume_text
from backend.services.resume_document import extract_docx_text, extract_pdf_text
from backend.services.resume_errors import ResumeInputError
from backend.services.resume_storage import store_upload


async def analyze_upload(upload: UploadFile) -> ResumeAnalysis:
    """Store privately during processing, extract fields, and always remove source."""
    path, extension = await store_upload(upload)
    try:
        text = extract_pdf_text(path) if extension == ".pdf" else extract_docx_text(path)
        return analyze_resume_text(text)
    finally:
        path.unlink(missing_ok=True)
