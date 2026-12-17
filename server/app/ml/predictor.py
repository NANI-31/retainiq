"""Churn scoring service bridging MongoDB/API payloads and the serialized Scikit-learn model."""

import pandas as pd

from app.core.constants import SNAKE_TO_TELCO_MAP, assign_risk_tier
from app.ml.explainer import build_recommended_actions, explain_customer_row
from app.ml.features import engineer_customer_features, normalize_customer_frame
from app.ml.registry import get_model_bundle


def estimate_ltv(monthly_charges: float, tenure_months: int, contract: str) -> float:
    """Estimate remaining expected customer lifetime value based on contract horizon."""
    horizon = {"Month-to-month": 10.0, "One year": 16.0, "Two year": 24.0}.get(contract, 12.0)
    tenure_bonus = min(max(tenure_months, 0) * 0.15, 6.0)
    return round(float(monthly_charges * (horizon + tenure_bonus)), 2)


def customer_doc_to_feature_row(doc: dict) -> dict:
    """Convert a MongoDB customers document into canonical Telco feature keys."""
    services = doc.get("services") or {}
    return {
        "customerID": doc.get("externalCustomerId", str(doc.get("_id", ""))),
        "gender": doc.get("gender"),
        "SeniorCitizen": doc.get("seniorCitizen", 0),
        "Partner": doc.get("partner"),
        "Dependents": doc.get("dependents"),
        "tenure": doc.get("tenureMonths", 0),
        "PhoneService": services.get("phoneService"),
        "MultipleLines": services.get("multipleLines"),
        "InternetService": services.get("internetService"),
        "OnlineSecurity": services.get("onlineSecurity"),
        "OnlineBackup": services.get("onlineBackup"),
        "DeviceProtection": services.get("deviceProtection"),
        "TechSupport": services.get("techSupport"),
        "StreamingTV": services.get("streamingTV"),
        "StreamingMovies": services.get("streamingMovies"),
        "Contract": doc.get("contract"),
        "PaperlessBilling": doc.get("paperlessBilling"),
        "PaymentMethod": doc.get("paymentMethod"),
        "MonthlyCharges": doc.get("monthlyCharges", 0.0),
        "TotalCharges": doc.get("totalCharges"),
    }


def apply_what_if_overrides(base_row: dict, overrides: dict) -> tuple[dict, dict]:
    """Apply snake_case or Telco-cased What-If overrides cleanly onto a feature row."""
    updated = dict(base_row)
    applied: dict = {}

    for raw_key, value in overrides.items():
        canonical = SNAKE_TO_TELCO_MAP.get(raw_key, raw_key)
        if canonical in updated:
            updated[canonical] = value
            applied[canonical] = value

    # Keep TotalCharges consistent if tenure or MonthlyCharges changed without explicit TotalCharges override
    if ("tenure" in applied or "MonthlyCharges" in applied) and "TotalCharges" not in applied:
        updated["TotalCharges"] = round(
            float(updated.get("tenure") or 0) * float(updated.get("MonthlyCharges") or 0.0),
            2,
        )

    return updated, applied


def score_feature_rows(
    rows: list[dict],
    *,
    threshold: float | None = None,
    include_drivers: bool = True,
) -> list[dict]:
    """Score one or more canonical or snake_case customer rows using the loaded model."""
    if not rows:
        return []

    bundle = get_model_bundle()
    if bundle is None:
        raise RuntimeError("ML model bundle is not loaded.")

    pipeline = bundle["pipeline"]
    active_threshold = float(threshold if threshold is not None else bundle["optimal_threshold"])
    model_version = str(bundle["model_version"])

    raw_df = normalize_customer_frame(pd.DataFrame(rows))
    engineered_df = engineer_customer_features(raw_df)
    probs = pipeline.predict_proba(engineered_df)[:, 1]

    results = []
    for raw_row, prob in zip(raw_df.to_dict(orient="records"), probs):
        prob_val = round(float(prob), 4)
        tier = assign_risk_tier(prob_val, active_threshold)
        monthly = float(raw_row.get("MonthlyCharges") or 0.0)
        tenure = int(raw_row.get("tenure") or 0)
        contract = str(raw_row.get("Contract") or "Month-to-month")
        ltv = estimate_ltv(monthly, tenure, contract)
        rev_at_risk = round(ltv * prob_val, 2)

        drivers = explain_customer_row(pipeline, raw_row, prob_val) if include_drivers else []
        actions = build_recommended_actions(raw_row, drivers, prob_val) if include_drivers else []

        results.append(
            {
                "external_customer_id": str(raw_row.get("customerID") or ""),
                "model_version": model_version,
                "churn_probability": prob_val,
                "threshold_used": active_threshold,
                "predicted_churn": prob_val >= active_threshold,
                "risk_tier": tier,
                "estimated_ltv": ltv,
                "revenue_at_risk": rev_at_risk,
                "top_drivers": drivers,
                "recommended_actions": actions,
            }
        )

    return results
