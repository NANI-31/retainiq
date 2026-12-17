"""Population Stability Index (PSI) and KS distribution drift monitoring."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from app.core.config import settings
from app.ml.features import engineer_customer_features
from app.ml.registry import SERVER_ROOT

DRIFT_NUMERIC_FIELDS = ["tenure", "MonthlyCharges", "TotalCharges", "avg_monthly_spend"]
DRIFT_CATEGORICAL_FIELDS = ["Contract", "InternetService", "PaymentMethod"]


def load_reference_stats() -> dict | None:
    """Load training-fold reference feature distributions from reference_stats.json."""
    path = Path(settings.reference_stats_path)
    if not path.is_absolute():
        path = SERVER_ROOT / path
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def calculate_psi(expected_props: list[float], actual_props: list[float], eps: float = 1e-4) -> float:
    """Compute Population Stability Index across aligned histogram bins."""
    exp = np.clip(np.asarray(expected_props, dtype=float), eps, None)
    act = np.clip(np.asarray(actual_props, dtype=float), eps, None)
    exp = exp / exp.sum()
    act = act / act.sum()
    psi = np.sum((act - exp) * np.log(act / exp))
    return round(float(psi), 4)


def _drift_status(psi_value: float) -> str:
    if psi_value >= 0.25:
        return "significant_drift"
    if psi_value >= 0.10:
        return "moderate_shift"
    return "stable"


def compute_drift_report(raw_df: pd.DataFrame, live_probs: np.ndarray | list[float]) -> dict:
    """Compare live customer features and predicted probabilities against training reference."""
    ref = load_reference_stats()
    if ref is None:
        return {"status": "unavailable", "reason": "reference_stats.json not found", "features": []}

    if raw_df.empty:
        return {"status": "no_data", "sample_size": 0, "features": [], "prediction_drift": None}

    feats_df = engineer_customer_features(raw_df)
    feature_reports = []

    for col in DRIFT_NUMERIC_FIELDS:
        col_ref = ref.get("numeric", {}).get(col)
        if not col_ref or col_ref.get("kind") != "continuous":
            continue
        series = feats_df[col].dropna().to_numpy(dtype=float)
        if len(series) == 0:
            continue

        edges = np.asarray(col_ref["bin_edges"], dtype=float)
        # Expand outer edges so extreme live values fall into boundary bins cleanly
        bounded_edges = edges.copy()
        bounded_edges[0] = min(bounded_edges[0], float(series.min()) - 1e-6)
        bounded_edges[-1] = max(bounded_edges[-1], float(series.max()) + 1e-6)

        counts, _ = np.histogram(series, bins=bounded_edges)
        actual_props = (counts / max(len(series), 1)).tolist()
        psi = calculate_psi(col_ref["proportions"], actual_props)

        # Two-sample KS approximation against synthetic quantile sample from ref
        ref_mean = float(col_ref.get("mean", 0.0))
        live_mean = round(float(np.mean(series)), 4)
        feature_reports.append(
            {
                "feature": col,
                "kind": "numeric",
                "psi": psi,
                "status": _drift_status(psi),
                "reference_mean": ref_mean,
                "live_mean": live_mean,
            }
        )

    for col in DRIFT_CATEGORICAL_FIELDS:
        col_ref = ref.get("categorical", {}).get(col)
        if not col_ref:
            continue
        live_vc = feats_df[col].fillna("Missing").astype(str).value_counts(normalize=True).to_dict()
        keys = sorted(set(col_ref.keys()) | set(live_vc.keys()))
        exp_props = [col_ref.get(k, 0.0) for k in keys]
        act_props = [live_vc.get(k, 0.0) for k in keys]
        psi = calculate_psi(exp_props, act_props)
        feature_reports.append(
            {
                "feature": col,
                "kind": "categorical",
                "psi": psi,
                "status": _drift_status(psi),
                "reference_top": max(col_ref.items(), key=lambda x: x[1])[0],
                "live_top": max(live_vc.items(), key=lambda x: x[1])[0] if live_vc else None,
            }
        )

    probs_arr = np.asarray(live_probs, dtype=float)
    pred_ref = ref.get("prediction_probability", {})
    pred_report = None
    if pred_ref and len(probs_arr) > 0:
        edges = np.asarray(pred_ref["bin_edges"], dtype=float)
        counts, _ = np.histogram(np.clip(probs_arr, 0.0, 1.0), bins=edges)
        act_props = (counts / max(len(probs_arr), 1)).tolist()
        pred_psi = calculate_psi(pred_ref["proportions"], act_props)
        ks_stat, ks_p = ks_2samp(
            np.repeat(
                (edges[:-1] + edges[1:]) / 2.0,
                np.maximum(np.round(np.asarray(pred_ref["proportions"]) * 500).astype(int), 1),
            ),
            probs_arr,
        )
        pred_report = {
            "psi": pred_psi,
            "ks_statistic": round(float(ks_stat), 4),
            "ks_p_value": round(float(ks_p), 4),
            "status": _drift_status(pred_psi),
            "reference_mean_prob": pred_ref["mean"],
            "live_mean_prob": round(float(np.mean(probs_arr)), 4),
        }

    overall_status = "stable"
    if any(f["status"] == "significant_drift" for f in feature_reports) or (
        pred_report and pred_report["status"] == "significant_drift"
    ):
        overall_status = "significant_drift"
    elif any(f["status"] == "moderate_shift" for f in feature_reports) or (
        pred_report and pred_report["status"] == "moderate_shift"
    ):
        overall_status = "moderate_shift"

    return {
        "model_version": ref.get("model_version"),
        "sample_size": int(len(raw_df)),
        "overall_status": overall_status,
        "features": sorted(feature_reports, key=lambda x: x["psi"], reverse=True),
        "prediction_drift": pred_report,
    }
