"""Admission assistant question endpoint."""

from fastapi import APIRouter

from backend.schemas.admission import AdmissionAnswer, AdmissionQuestion
from backend.services.admission_rag_service import answer_admission_question


router = APIRouter(prefix="/admissions", tags=["admission assistant"])


@router.post("/ask", response_model=AdmissionAnswer)
def ask_admission_question(request: AdmissionQuestion) -> AdmissionAnswer:
    return answer_admission_question(request.question)
