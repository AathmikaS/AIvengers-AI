"""Load the validated academic performance pipeline and predict one record."""

from functools import lru_cache
import json
from pathlib import Path

import joblib
import pandas as pd

from backend.config import PROJECT_ROOT
from backend.schemas.performance import AcademicPerformanceInput, AcademicPerformancePrediction


MODEL_PATH = PROJECT_ROOT / "models" / "student_performance_pipeline.joblib"
METADATA_PATH = PROJECT_ROOT / "models" / "student_performance_metadata.json"


@lru_cache(maxsize=1)
def _load_artifacts(model_path: Path = MODEL_PATH, metadata_path: Path = METADATA_PATH):
    if not model_path.is_file() or not metadata_path.is_file():
        raise RuntimeError("Performance model is not trained. Run scripts/train_performance_model.py first.")
    model_bundle = joblib.load(model_path)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    return model_bundle, metadata


def predict_performance(
    academic_data: AcademicPerformanceInput,
    *,
    model_path: Path = MODEL_PATH,
    metadata_path: Path = METADATA_PATH,
) -> AcademicPerformancePrediction:
    """Return the model output and its non-high-stakes interpretation notice."""
    bundle, metadata = _load_artifacts(model_path, metadata_path)
    features = pd.DataFrame([academic_data.model_dump()]).reindex(columns=bundle["feature_names"])
    pipeline = bundle["pipeline"]
    probability_index = list(pipeline.classes_).index(1)
    below_probability = float(pipeline.predict_proba(features)[0][probability_index])
    outcome = "below_threshold" if below_probability >= bundle["decision_threshold"] else "at_or_above_threshold"
    return AcademicPerformancePrediction(
        predicted_outcome=outcome,
        below_threshold_probability=round(below_probability, 4),
        model_name=metadata["selected_model"],
        evaluation_summary=(
            f"Held-out accuracy {metadata['test_metrics'][metadata['selected_model']]['accuracy']:.3f}; "
            f"below-threshold F1 {metadata['test_metrics'][metadata['selected_model']]['f1']:.3f}."
        ),
    )
