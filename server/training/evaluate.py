"""Held-out evaluation, calibration reliability, PR curve, and permutation importance."""

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance
from sklearn.metrics import precision_recall_curve

from app.core.constants import MODEL_FEATURE_COLUMNS
from app.ml.preprocessing import compute_classification_metrics
from training.dataset import ARTIFACTS_DIR, DEFAULT_DATA_PATH, DEFAULT_MODEL_PATH, load_telco_split


def evaluate_model(
    csv_path: Path = DEFAULT_DATA_PATH,
    model_path: Path = DEFAULT_MODEL_PATH,
    report_path: Path | None = None,
) -> dict:
    """Evaluate the exported Joblib model bundle strictly on the held-out test split."""
    if report_path is None:
        report_path = ARTIFACTS_DIR / "evaluation_report.json"

    bundle = joblib.load(model_path)
    pipeline = bundle["pipeline"]
    optimal_threshold = float(bundle["optimal_threshold"])

    _, X_test, _, y_test, _ = load_telco_split(csv_path=csv_path)
    y_true = y_test.to_numpy()
    y_prob = pipeline.predict_proba(X_test)[:, 1]

    metrics_default = compute_classification_metrics(y_true, y_prob, threshold=0.50)
    metrics_optimal = compute_classification_metrics(y_true, y_prob, threshold=optimal_threshold)

    frac_pos, mean_pred = calibration_curve(y_true, y_prob, n_bins=10, strategy="uniform")
    calibration_bins = [
        {"mean_predicted": round(float(mp), 4), "fraction_positive": round(float(fp), 4)}
        for mp, fp in zip(mean_pred, frac_pos)
    ]

    prec, rec, pr_thresh = precision_recall_curve(y_true, y_prob)
    step = max(len(pr_thresh) // 40, 1)
    pr_curve = [
        {
            "threshold": round(float(pr_thresh[i]), 4),
            "precision": round(float(prec[i]), 4),
            "recall": round(float(rec[i]), 4),
        }
        for i in range(0, len(pr_thresh), step)
    ]

    perm = permutation_importance(
        pipeline,
        X_test,
        y_true,
        scoring="average_precision",
        n_repeats=10,
        random_state=42,
        n_jobs=-1,
    )
    importance_rows = sorted(
        [
            {
                "feature": feat,
                "importance_mean": round(float(mean), 5),
                "importance_std": round(float(std), 5),
            }
            for feat, mean, std in zip(MODEL_FEATURE_COLUMNS, perm.importances_mean, perm.importances_std)
        ],
        key=lambda row: row["importance_mean"],
        reverse=True,
    )

    report = {
        "model_version": bundle["model_version"],
        "algorithm": bundle["algorithm"],
        "test_size": int(len(X_test)),
        "positive_rate": round(float(np.mean(y_true)), 4),
        "metrics_at_0_50": metrics_default,
        "metrics_at_optimal_threshold": metrics_optimal,
        "calibration_curve": calibration_bins,
        "pr_curve": pr_curve,
        "permutation_importance": importance_rows,
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    summary = evaluate_model()
    print(json.dumps(summary["metrics_at_optimal_threshold"], indent=2))
