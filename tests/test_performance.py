"""Performance prediction request validation and trained pipeline output tests."""

import json

import pytest
from pydantic import ValidationError

from backend.main import app
from backend.routers.performance import predict_student_performance
from backend.schemas.performance import AcademicPerformanceInput, AcademicPerformancePrediction
from backend.services.performance_prediction_service import _load_artifacts, predict_performance
from scripts.train_performance_model import (
    DEFAULT_DATA,
    DEFAULT_METADATA,
    FEATURE_NAMES,
    train_and_evaluate,
)


def valid_payload() -> dict:
    return {
        "studytime": 2,
        "failures": 0,
        "schoolsup": "no",
        "famsup": "yes",
        "paid": "no",
        "activities": "yes",
        "higher": "yes",
        "internet": "yes",
        "G1": 12,
        "G2": 13,
    }


@pytest.mark.parametrize(
    "field,value",
    [
        ("studytime", 0),
        ("studytime", 5),
        ("failures", 4),
        ("G1", -1),
        ("G2", 21),
        ("schoolsup", "sometimes"),
        ("internet", None),
    ],
)
def test_prediction_schema_rejects_invalid_academic_values(field: str, value) -> None:
    payload = valid_payload()
    payload[field] = value
    with pytest.raises(ValidationError):
        AcademicPerformanceInput(**payload)


def test_prediction_schema_rejects_missing_or_unexpected_fields() -> None:
    payload = valid_payload()
    payload.pop("G2")
    with pytest.raises(ValidationError):
        AcademicPerformanceInput(**payload)
    payload = valid_payload() | {"G3": 19}
    with pytest.raises(ValidationError):
        AcademicPerformanceInput(**payload)


def test_trained_model_returns_structured_prediction() -> None:
    result = predict_student_performance(AcademicPerformanceInput(**valid_payload()))
    assert isinstance(result, AcademicPerformancePrediction)
    assert result.predicted_outcome in {"below_threshold", "at_or_above_threshold"}
    assert 0 <= result.below_threshold_probability <= 1
    assert result.probability_is_calibrated is False
    assert "G3 below 10" in result.target_definition
    assert result.model_name == "Random Forest"
    assert "supportive discussion only" in result.limitation_notice


def test_training_holdout_leakage_checks_and_saved_model_reload(tmp_path) -> None:
    if not DEFAULT_DATA.is_file():
        pytest.skip("Local UCI student-mat.csv is not present; see the dataset guide to obtain it.")
    model_path = tmp_path / "pipeline.joblib"
    metadata_path = tmp_path / "metadata.json"
    metadata = train_and_evaluate(DEFAULT_DATA, model_path, metadata_path)
    saved_metadata = json.loads(DEFAULT_METADATA.read_text(encoding="utf-8"))

    assert model_path.is_file() and metadata_path.is_file()
    assert "G3" not in FEATURE_NAMES and "absences" not in FEATURE_NAMES
    assert set(metadata["excluded_target_or_post_target_features"]) == {"G3", "absences"}
    diagnostics = metadata["data_quality"]
    assert diagnostics["training_rows"] + diagnostics["test_rows"] == diagnostics["source_rows"]
    assert diagnostics["training_rows"] == 316 and diagnostics["test_rows"] == 79
    selected_cv_f1 = metadata["selection_cv_metrics"][metadata["selected_model"]]["f1_mean"]
    assert selected_cv_f1 == max(metric["f1_mean"] for metric in metadata["selection_cv_metrics"].values())
    assert metadata["selected_model"] == saved_metadata["selected_model"]
    assert metadata["test_metrics"] == saved_metadata["test_metrics"]
    selected_metrics = metadata["test_metrics"][metadata["selected_model"]]
    confusion = selected_metrics["confusion_matrix_labels_below_then_at_or_above"]
    assert sum(sum(row) for row in confusion) == diagnostics["test_rows"]

    _load_artifacts.cache_clear()
    bundle, loaded_metadata = _load_artifacts(model_path, metadata_path)
    assert loaded_metadata["selected_model"] == metadata["selected_model"]
    assert list(bundle["feature_names"]) == FEATURE_NAMES
    prediction = predict_performance(
        AcademicPerformanceInput(**valid_payload()), model_path=model_path, metadata_path=metadata_path
    )
    assert prediction.model_name == metadata["selected_model"]
    assert prediction.predicted_outcome in {"below_threshold", "at_or_above_threshold"}
    assert 0 <= prediction.below_threshold_probability <= 1


def test_performance_prediction_endpoint_is_registered() -> None:
    assert "post" in app.openapi()["paths"]["/performance/predict"]
