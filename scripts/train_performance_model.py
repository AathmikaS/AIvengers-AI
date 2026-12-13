"""Train and evaluate real pass-threshold classifiers on UCI math records."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = PROJECT_ROOT / "data" / "raw" / "uci_student_performance" / "student-mat.csv"
DEFAULT_MODEL = PROJECT_ROOT / "models" / "student_performance_pipeline.joblib"
DEFAULT_METADATA = PROJECT_ROOT / "models" / "student_performance_metadata.json"
RANDOM_SEED = 42
TEST_SIZE = 0.20
TARGET_COLUMN = "G3"
PASS_THRESHOLD = 10
NUMERIC_FEATURES = ["studytime", "failures", "G1", "G2"]
CATEGORICAL_FEATURES = ["schoolsup", "famsup", "paid", "activities", "higher", "internet"]
FEATURE_NAMES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def build_preprocessor() -> ColumnTransformer:
    numeric = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
        ]
    )
    categorical = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("one_hot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        [
            ("numeric", numeric, NUMERIC_FEATURES),
            ("categorical", categorical, CATEGORICAL_FEATURES),
        ],
        sparse_threshold=0.0,
    )


def candidate_models() -> dict[str, object]:
    return {
        "Logistic Regression": LogisticRegression(
            max_iter=2000, class_weight="balanced", random_state=RANDOM_SEED
        ),
        "Decision Tree": DecisionTreeClassifier(
            class_weight="balanced", random_state=RANDOM_SEED
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=300, class_weight="balanced", random_state=RANDOM_SEED, n_jobs=1
        ),
        "Gradient Boosting": GradientBoostingClassifier(random_state=RANDOM_SEED),
    }


def _binary_metrics(y_true, predicted, probabilities) -> dict:
    return {
        "accuracy": round(float(accuracy_score(y_true, predicted)), 4),
        "precision": round(float(precision_score(y_true, predicted, pos_label=1, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, predicted, pos_label=1, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, predicted, pos_label=1, zero_division=0)), 4),
        "confusion_matrix_labels_below_then_at_or_above": confusion_matrix(
            y_true, predicted, labels=[1, 0]
        ).tolist(),
        "roc_auc": round(float(roc_auc_score(y_true, probabilities)), 4),
    }


def train_and_evaluate(
    dataset_path: Path = DEFAULT_DATA,
    model_path: Path = DEFAULT_MODEL,
    metadata_path: Path = DEFAULT_METADATA,
) -> dict:
    """Inspect source data, compare models with train-only CV, then test once."""
    if not dataset_path.is_file():
        raise FileNotFoundError(
            f"Dataset not found at {dataset_path}. Download UCI Student Performance and place "
            "student-mat.csv there; see docs/performance-prediction-dataset.md."
        )
    frame = pd.read_csv(dataset_path, sep=";")
    missing_by_column = frame.isna().sum().to_dict()
    duplicate_count = int(frame.duplicated().sum())
    if TARGET_COLUMN not in frame.columns or not set(FEATURE_NAMES).issubset(frame.columns):
        raise ValueError("The UCI math data does not contain the documented feature and target columns")

    source_rows = len(frame)
    target_grade = pd.to_numeric(frame[TARGET_COLUMN], errors="raise")
    features = frame[FEATURE_NAMES].copy()
    target = (target_grade < PASS_THRESHOLD).astype(int)  # positive label is below passing threshold
    class_counts = {
        "below_threshold": int(target.sum()),
        "at_or_above_threshold": int((target == 0).sum()),
    }
    if target.nunique() != 2:
        raise ValueError("Both target classes are required for stratified classification and ROC-AUC")

    train_x, test_x, train_y, test_y = train_test_split(
        features,
        target,
        test_size=TEST_SIZE,
        random_state=RANDOM_SEED,
        stratify=target,
    )
    cross_validation = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    cv_scores: dict[str, dict[str, float]] = {}
    fitted_candidates = {}
    test_metrics = {}
    for model_name, estimator in candidate_models().items():
        pipeline = Pipeline([("preprocessor", build_preprocessor()), ("classifier", estimator)])
        cv = cross_validate(
            pipeline,
            train_x,
            train_y,
            cv=cross_validation,
            scoring={"f1": "f1", "roc_auc": "roc_auc"},
            n_jobs=1,
            return_train_score=False,
        )
        cv_scores[model_name] = {
            "f1_mean": round(float(cv["test_f1"].mean()), 4),
            "f1_std": round(float(cv["test_f1"].std()), 4),
            "roc_auc_mean": round(float(cv["test_roc_auc"].mean()), 4),
        }
        pipeline.fit(train_x, train_y)
        probabilities = pipeline.predict_proba(test_x)[:, list(pipeline.classes_).index(1)]
        predictions = pipeline.predict(test_x)
        test_metrics[model_name] = _binary_metrics(test_y, predictions, probabilities)
        fitted_candidates[model_name] = pipeline

    # Model selection uses only mean CV F1 on the training partition. The holdout
    # test scores are reported for comparison but do not determine this selection.
    selected_name = max(candidate_models(), key=lambda name: cv_scores[name]["f1_mean"])
    selected_pipeline = fitted_candidates[selected_name]
    model_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)

    diagnostics = {
        "source_rows": source_rows,
        "training_rows": len(train_x),
        "test_rows": len(test_x),
        "missing_values_by_column": {name: int(count) for name, count in missing_by_column.items()},
        "missing_value_total": int(sum(missing_by_column.values())),
        "exact_duplicate_rows": duplicate_count,
        "target_class_counts": class_counts,
    }
    metadata = {
        "dataset": "UCI Student Performance - Mathematics course (student-mat.csv)",
        "source_url": "https://archive.ics.uci.edu/dataset/320/student%2Bperformance",
        "license": "CC BY 4.0; attribution required",
        "target_definition": "G3 < 10 is below_threshold; G3 >= 10 is at_or_above_threshold",
        "positive_class": "below_threshold",
        "prediction_timepoint": "After the second course period; G1 and G2 are available then.",
        "excluded_target_or_post_target_features": ["G3", "absences"],
        "feature_names": FEATURE_NAMES,
        "random_seed": RANDOM_SEED,
        "test_size": TEST_SIZE,
        "stratified_split": True,
        "training_cross_validation": "5-fold StratifiedKFold; model selection by mean positive-class F1",
        "selected_model": selected_name,
        "selection_cv_metrics": cv_scores,
        "test_metrics": test_metrics,
        "data_quality": diagnostics,
        "sklearn_version": sklearn.__version__,
        "decision_threshold": 0.5,
        "limitations": [
            "Small historic sample from two Portuguese schools; performance may not transfer to other populations or present-day settings.",
            "G1 and G2 are valid early course grades for the stated timepoint but are strongly associated with G3.",
            "Probability outputs are not calibrated and should not be interpreted as certainty.",
            "Use only for supportive discussion; never for exclusion or high-stakes decisions.",
        ],
    }
    joblib.dump(
        {
            "pipeline": selected_pipeline,
            "feature_names": FEATURE_NAMES,
            "decision_threshold": 0.5,
            "outcome_by_label": {"1": "below_threshold", "0": "at_or_above_threshold"},
        },
        model_path,
    )
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--model-output", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--metadata-output", type=Path, default=DEFAULT_METADATA)
    arguments = parser.parse_args()
    report = train_and_evaluate(arguments.dataset, arguments.model_output, arguments.metadata_output)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
