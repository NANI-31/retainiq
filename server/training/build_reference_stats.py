"""Export training-fold reference distributions for PSI/KS drift monitoring."""

import json
from pathlib import Path

import joblib
import numpy as np

from app.core.constants import CATEGORICAL_FEATURE_COLUMNS, NUMERIC_FEATURE_COLUMNS
from training.dataset import ARTIFACTS_DIR, DEFAULT_DATA_PATH, DEFAULT_MODEL_PATH, load_telco_split


def build_reference_profile(
    csv_path: Path = DEFAULT_DATA_PATH,
    model_path: Path = DEFAULT_MODEL_PATH,
    output_path: Path | None = None,
) -> dict:
    """Compute reference feature bin edges/proportions strictly from the training split."""
    if output_path is None:
        output_path = ARTIFACTS_DIR / "reference_stats.json"

    bundle = joblib.load(model_path)
    pipeline = bundle["pipeline"]
    X_train, _, _, _, _ = load_telco_split(csv_path=csv_path)

    numeric_stats = {}
    for col in NUMERIC_FEATURE_COLUMNS:
        series = X_train[col].dropna().to_numpy(dtype=float)
        if len(np.unique(series)) <= 3:
            values, counts = np.unique(series, return_counts=True)
            numeric_stats[col] = {
                "kind": "discrete",
                "values": [float(v) for v in values],
                "proportions": [round(float(c / len(series)), 6) for c in counts],
                "mean": round(float(np.mean(series)), 4),
                "std": round(float(np.std(series)), 4),
            }
        else:
            quantiles = np.unique(np.quantile(series, np.linspace(0, 1, 11)))
            if len(quantiles) < 3:
                quantiles = np.linspace(float(series.min()), float(series.max()) + 1e-6, 6)
            counts, edges = np.histogram(series, bins=quantiles)
            numeric_stats[col] = {
                "kind": "continuous",
                "bin_edges": [round(float(e), 6) for e in edges],
                "proportions": [round(float(c / max(len(series), 1)), 6) for c in counts],
                "mean": round(float(np.mean(series)), 4),
                "std": round(float(np.std(series)), 4),
            }

    categorical_stats = {}
    for col in CATEGORICAL_FEATURE_COLUMNS:
        vc = X_train[col].fillna("Missing").astype(str).value_counts(normalize=True)
        categorical_stats[col] = {str(k): round(float(v), 6) for k, v in vc.items()}

    train_probs = pipeline.predict_proba(X_train)[:, 1]
    prob_edges = np.linspace(0.0, 1.0, 11)
    prob_counts, _ = np.histogram(train_probs, bins=prob_edges)

    profile = {
        "model_version": bundle["model_version"],
        "reference_rows": int(len(X_train)),
        "numeric": numeric_stats,
        "categorical": categorical_stats,
        "prediction_probability": {
            "bin_edges": [round(float(e), 2) for e in prob_edges],
            "proportions": [round(float(c / max(len(train_probs), 1)), 6) for c in prob_counts],
            "mean": round(float(np.mean(train_probs)), 4),
        },
    }
    output_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    return profile


if __name__ == "__main__":
    prof = build_reference_profile()
    print(f"Reference stats exported for {prof['reference_rows']} training rows.")
