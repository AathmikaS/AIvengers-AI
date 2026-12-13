"""Student performance prediction API endpoint."""

from fastapi import APIRouter, HTTPException

from backend.schemas.performance import AcademicPerformanceInput, AcademicPerformancePrediction
from backend.services.performance_prediction_service import predict_performance


router = APIRouter(prefix="/performance", tags=["student performance"])


@router.post("/predict", response_model=AcademicPerformancePrediction)
def predict_student_performance(
    academic_data: AcademicPerformanceInput,
) -> AcademicPerformancePrediction:
    try:
        return predict_performance(academic_data)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
