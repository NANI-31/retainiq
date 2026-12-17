"""Cost-sensitive threshold optimization curve generation."""

import json
from pathlib import Path

import joblib

from app.core.constants import DEFAULT_COST_CONFIG
from app.ml.preprocessing import evaluate_threshold_economics
from training.dataset import ARTIFACTS_DIR, DEFAULT_DATA_PATH, DEFAULT_MODEL_PATH, load_telco_split


def generate_threshold_report(
    csv_path: Path = DEFAULT_DATA_PATH,
    model_path: Path = DEFAULT_MODEL_PATH,
    output_path: Path | None = None,
) -> dict:
    """Compute held-out cost-benefit curve across probability thresholds."""
    if output_path is None:
        output_path = ARTIFACTS_DIR / "threshold_curve.json"

    bundle = joblib.load(model_path)
    pipeline = bundle["pipeline"]
    cost_cfg = bundle.get("cost_config", DEFAULT_COST_CONFIG)

    _, X_test, _, y_test, _ = load_telco_split(csv_path=csv_path)
    y_prob = pipeline.predict_proba(X_test)[:, 1]

    economics = evaluate_threshold_economics(
        y_true=y_test.to_numpy(),
        y_prob=y_prob,
        fn_cost=cost_cfg["fn_cost"],
        fp_cost=cost_cfg["fp_cost"],
        intervention_cost=cost_cfg["intervention_cost"],
        save_rate=cost_cfg["save_rate"],
    )
    economics["model_version"] = bundle["model_version"]
    economics["train_selected_threshold"] = float(bundle["optimal_threshold"])
    output_path.write_text(json.dumps(economics, indent=2), encoding="utf-8")
    return economics


if __name__ == "__main__":
    report = generate_threshold_report()
    print("Optimal by savings (test):", json.dumps(report["optimal_by_savings"], indent=2))
