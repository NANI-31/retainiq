"""Local reference-baseline perturbation explainer and deterministic retention playbooks."""

import pandas as pd

from app.ml.features import engineer_customer_features

EXPLAINED_FIELDS = {
    "Contract": "Two year",
    "tenure": 30.0,
    "InternetService": "DSL",
    "TechSupport": "Yes",
    "OnlineSecurity": "Yes",
    "PaymentMethod": "Bank transfer (automatic)",
    "MonthlyCharges": 647.50,
    "PaperlessBilling": "No",
    "OnlineBackup": "Yes",
    "DeviceProtection": "Yes",
    "Partner": "Yes",
    "Dependents": "Yes",
    "SeniorCitizen": 0,
}


def explain_customer_row(pipeline, raw_row: dict, base_prob: float, top_n: int = 6) -> list[dict]:
    """Compute signed churn-probability impact per customer attribute via vectorized perturbation."""
    perturbed_rows = []
    field_keys = []

    for field, ref_val in EXPLAINED_FIELDS.items():
        if raw_row.get(field) == ref_val:
            continue
        candidate = dict(raw_row)
        candidate[field] = ref_val
        perturbed_rows.append(candidate)
        field_keys.append(field)

    if not perturbed_rows:
        return []

    batch_df = engineer_customer_features(pd.DataFrame(perturbed_rows))
    ref_probs = pipeline.predict_proba(batch_df)[:, 1]

    drivers = []
    for field, ref_prob in zip(field_keys, ref_probs):
        impact = round(float(base_prob - ref_prob), 4)
        if abs(impact) < 0.002:
            continue
        drivers.append(
            {
                "feature": field,
                "value": str(raw_row.get(field)),
                "impact": impact,
                "direction": "increases_risk" if impact > 0 else "reduces_risk",
            }
        )

    drivers.sort(key=lambda d: abs(d["impact"]), reverse=True)
    return drivers[:top_n]


def build_recommended_actions(raw_row: dict, drivers: list[dict], probability: float) -> list[str]:
    """Map customer attributes and ML risk drivers to concrete retention interventions."""
    actions: list[str] = []
    risk_features = {d["feature"] for d in drivers if d["direction"] == "increases_risk"}

    if raw_row.get("Contract") == "Month-to-month" and ("Contract" in risk_features or probability >= 0.35):
        actions.append("Offer a 1-year contract upgrade with a 10–15% loyalty rate lock.")

    if raw_row.get("InternetService") == "Fiber optic" and raw_row.get("TechSupport") == "No":
        actions.append("Bundle complimentary Tech Support for 90 days to reduce Fiber optic service friction.")

    if raw_row.get("InternetService") != "No" and raw_row.get("OnlineSecurity") == "No":
        actions.append("Activate an Online Security protection add-on trial to deepen product stickiness.")

    if raw_row.get("PaymentMethod") == "Electronic check":
        actions.append("Incentivize switching from Electronic check to automatic bank/card billing (₹50/mo credit).")

    tenure = float(raw_row.get("tenure") or 0)
    if tenure <= 6 and probability >= 0.30:
        actions.append("Schedule a 30-day onboarding & billing check-in with Customer Success.")

    if not actions:
        actions.append("Maintain standard lifecycle check-ins; no immediate high-cost incentive required.")

    return actions[:4]
