"""Scikit-learn preprocessing pipeline and threshold-economics utilities."""

from typing import Any

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, brier_score_loss, fbeta_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.core.constants import CATEGORICAL_FEATURE_COLUMNS, DEFAULT_COST_CONFIG, NUMERIC_FEATURE_COLUMNS


def build_preprocessor() -> ColumnTransformer:
    """Build a leakage-safe ColumnTransformer fit exclusively inside CV/training folds."""
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, NUMERIC_FEATURE_COLUMNS),
            ("cat", categorical_pipeline, CATEGORICAL_FEATURE_COLUMNS),
        ],
        remainder="drop",
    )


def extract_feature_names(preprocessor: ColumnTransformer) -> list[str]:
    """Return ordered output feature names after ColumnTransformer encoding."""
    try:
        return [str(name) for name in preprocessor.get_feature_names_out()]
    except Exception:
        names = [f"num__{col}" for col in NUMERIC_FEATURE_COLUMNS]
        cat_encoder = preprocessor.named_transformers_["cat"].named_steps["encoder"]
        for col, cats in zip(CATEGORICAL_FEATURE_COLUMNS, cat_encoder.categories_):
            names.extend([f"cat__{col}_{cat}" for cat in cats])
        return names


def compute_classification_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.50,
) -> dict[str, Any]:
    """Compute imbalance-aware classification, calibration, and confusion metrics."""
    y_pred = (y_prob >= threshold).astype(int)
    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())

    return {
        "threshold": round(float(threshold), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(fbeta_score(y_true, y_pred, beta=1.0, zero_division=0)), 4),
        "f2": round(float(fbeta_score(y_true, y_pred, beta=2.0, zero_division=0)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "accuracy": round(float((tp + tn) / max(len(y_true), 1)), 4),
        "confusion_matrix": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
    }


def evaluate_threshold_economics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    fn_cost: float = DEFAULT_COST_CONFIG["fn_cost"],
    fp_cost: float = DEFAULT_COST_CONFIG["fp_cost"],
    intervention_cost: float = DEFAULT_COST_CONFIG["intervention_cost"],
    save_rate: float = DEFAULT_COST_CONFIG["save_rate"],
    thresholds: np.ndarray | None = None,
) -> dict[str, Any]:
    """Sweep probability thresholds and maximize Expected Net Retention Savings."""
    if thresholds is None:
        thresholds = np.round(np.arange(0.10, 0.91, 0.05), 2)

    curve: list[dict[str, Any]] = []
    best_by_savings: dict[str, Any] | None = None
    best_by_f2: dict[str, Any] | None = None
    total_churners = int((y_true == 1).sum())
    baseline_churn_loss = total_churners * fn_cost

    for th in thresholds:
        metrics = compute_classification_metrics(y_true, y_prob, float(th))
        cm = metrics["confusion_matrix"]
        tp, fp, fn = cm["tp"], cm["fp"], cm["fn"]

        gross_saved = tp * save_rate * fn_cost
        intervention_spend = (tp + fp) * intervention_cost
        fp_waste = fp * fp_cost
        expected_net_savings = gross_saved - intervention_spend - fp_waste
        total_cost_with_model = (fn * fn_cost) + ((tp * (1.0 - save_rate)) * fn_cost) + intervention_spend + fp_waste

        point = {
            "threshold": float(th),
            "precision": metrics["precision"],
            "recall": metrics["recall"],
            "f1": metrics["f1"],
            "f2": metrics["f2"],
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": cm["tn"],
            "targeted_customers": tp + fp,
            "gross_saved": round(float(gross_saved), 2),
            "intervention_spend": round(float(intervention_spend), 2),
            "fp_waste": round(float(fp_waste), 2),
            "expected_net_savings": round(float(expected_net_savings), 2),
            "net_loss_reduction": round(float(baseline_churn_loss - total_cost_with_model), 2),
        }
        curve.append(point)

        if best_by_savings is None or point["expected_net_savings"] > best_by_savings["expected_net_savings"]:
            best_by_savings = point
        if best_by_f2 is None or point["f2"] > best_by_f2["f2"]:
            best_by_f2 = point

    return {
        "cost_config": {
            "fn_cost": fn_cost,
            "fp_cost": fp_cost,
            "intervention_cost": intervention_cost,
            "save_rate": save_rate,
        },
        "baseline_churn_loss": round(float(baseline_churn_loss), 2),
        "optimal_by_savings": best_by_savings,
        "optimal_by_f2": best_by_f2,
        "curve": curve,
    }
