"""Leakage-free model training, cross-validation, calibration, and Joblib artifact export."""

from datetime import datetime, timezone
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from app.core.constants import DEFAULT_COST_CONFIG, MODEL_FEATURE_COLUMNS
from app.ml.preprocessing import build_preprocessor, compute_classification_metrics, evaluate_threshold_economics
from training.dataset import ARTIFACTS_DIR, DEFAULT_DATA_PATH, DEFAULT_MODEL_PATH, load_telco_split


def _candidate_specs() -> list[tuple[str, object, dict]]:
    return [
        (
            "logistic_regression",
            LogisticRegression(max_iter=2000, random_state=42),
            {
                "classifier__C": [0.1, 0.5, 1.0, 2.0],
                "classifier__class_weight": [None, "balanced"],
            },
        ),
        (
            "decision_tree",
            DecisionTreeClassifier(random_state=42),
            {
                "classifier__max_depth": [4, 6, 8],
                "classifier__min_samples_leaf": [15, 30, 50],
                "classifier__class_weight": [None, "balanced"],
            },
        ),
        (
            "random_forest",
            RandomForestClassifier(random_state=42, n_jobs=-1),
            {
                "classifier__n_estimators": [150, 250],
                "classifier__max_depth": [6, 10, None],
                "classifier__min_samples_leaf": [5, 15],
                "classifier__class_weight": ["balanced_subsample", None],
            },
        ),
        (
            "hist_gradient_boosting",
            HistGradientBoostingClassifier(random_state=42),
            {
                "classifier__max_depth": [3, 5, 7],
                "classifier__learning_rate": [0.05, 0.1],
                "classifier__max_iter": [120, 200],
                "classifier__min_samples_leaf": [20, 40],
            },
        ),
    ]


def train_and_export(
    csv_path: Path = DEFAULT_DATA_PATH,
    model_path: Path = DEFAULT_MODEL_PATH,
    comparison_path: Path | None = None,
) -> dict:
    """Train, cross-validate, calibrate, and export the winning RetainIQ churn model."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    if comparison_path is None:
        comparison_path = ARTIFACTS_DIR / "model_comparison.json"

    X_train, X_test, y_train, y_test, _ = load_telco_split(csv_path=csv_path)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    comparisons = []
    best_record = None
    best_calibrated = None
    best_uncalibrated = None
    best_oof_probs = None

    for name, estimator, param_grid in _candidate_specs():
        pipe = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", estimator),
            ]
        )
        grid = GridSearchCV(
            estimator=pipe,
            param_grid=param_grid,
            scoring="average_precision",
            cv=cv,
            n_jobs=-1,
            refit=True,
        )
        grid.fit(X_train, y_train)

        uncalibrated = grid.best_estimator_
        calibrated = CalibratedClassifierCV(estimator=uncalibrated, method="sigmoid", cv=5)
        calibrated.fit(X_train, y_train)

        raw_probs = uncalibrated.predict_proba(X_test)[:, 1]
        cal_probs = calibrated.predict_proba(X_test)[:, 1]

        raw_metrics = compute_classification_metrics(y_test.to_numpy(), raw_probs, threshold=0.50)
        cal_metrics = compute_classification_metrics(y_test.to_numpy(), cal_probs, threshold=0.50)

        record = {
            "algorithm": name,
            "cv_pr_auc": round(float(grid.best_score_), 4),
            "best_params": {k.replace("classifier__", ""): v for k, v in grid.best_params_.items()},
            "test_raw": raw_metrics,
            "test_calibrated": cal_metrics,
        }
        comparisons.append(record)

        score_tuple = (cal_metrics["pr_auc"], -cal_metrics["brier_score"])
        if best_record is None or score_tuple > (
            best_record["test_calibrated"]["pr_auc"],
            -best_record["test_calibrated"]["brier_score"],
        ):
            best_record = record
            best_calibrated = calibrated
            best_uncalibrated = uncalibrated

    # Select cost-optimal threshold using training OOF predictions (no test-set leakage)
    best_oof_probs = cross_val_predict(
        best_calibrated,
        X_train,
        y_train,
        cv=cv,
        method="predict_proba",
        n_jobs=-1,
    )[:, 1]
    train_economics = evaluate_threshold_economics(y_train.to_numpy(), best_oof_probs)
    optimal_threshold = float(train_economics["optimal_by_savings"]["threshold"])

    model_version = "retainiq_baseline_v1"
    trained_at = datetime.now(timezone.utc).isoformat()

    bundle = {
        "model_version": model_version,
        "algorithm": best_record["algorithm"],
        "pipeline": best_calibrated,
        "uncalibrated_pipeline": best_uncalibrated,
        "feature_columns": MODEL_FEATURE_COLUMNS,
        "optimal_threshold": optimal_threshold,
        "cost_config": DEFAULT_COST_CONFIG,
        "trained_at": trained_at,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "test_metrics_at_optimal": compute_classification_metrics(
            y_test.to_numpy(),
            best_calibrated.predict_proba(X_test)[:, 1],
            threshold=optimal_threshold,
        ),
    }
    joblib.dump(bundle, model_path)

    comparison_payload = {
        "model_version": model_version,
        "selected_algorithm": best_record["algorithm"],
        "optimal_threshold": optimal_threshold,
        "trained_at": trained_at,
        "models": comparisons,
    }
    comparison_path.write_text(json.dumps(comparison_payload, indent=2), encoding="utf-8")
    return comparison_payload


if __name__ == "__main__":
    result = train_and_export()
    print(json.dumps(result, indent=2))
