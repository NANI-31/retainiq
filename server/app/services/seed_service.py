"""Seeds a newly created organization with IBM Telco sample customers and baseline ML predictions."""

from datetime import datetime, timezone
import json
from pathlib import Path

from bson import ObjectId
import pandas as pd

from app.core.constants import CampaignStatus, DEFAULT_COST_CONFIG, assign_risk_tier
from app.ml.features import engineer_customer_features
from app.ml.predictor import estimate_ltv
from app.ml.registry import SERVER_ROOT, get_model_bundle

DATA_CSV_PATH = SERVER_ROOT.parent / "data" / "telco_customer_churn.csv"
ARTIFACTS_DIR = SERVER_ROOT / "artifacts"


async def ensure_model_registry_seeded(db) -> None:
    """Persist baseline modelVersion and modelEvaluation documents once if missing."""
    comp_path = ARTIFACTS_DIR / "model_comparison.json"
    eval_path = ARTIFACTS_DIR / "evaluation_report.json"
    thresh_path = ARTIFACTS_DIR / "threshold_curve.json"
    if not comp_path.exists():
        return

    comp = json.loads(comp_path.read_text(encoding="utf-8"))
    eval_rep = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}
    thresh_rep = json.loads(thresh_path.read_text(encoding="utf-8")) if thresh_path.exists() else {}

    version_tag = comp["model_version"]
    existing = await db["modelVersions"].find_one({"versionTag": version_tag})
    if not existing:
        await db["modelVersions"].insert_one(
            {
                "versionTag": version_tag,
                "algorithm": comp["selected_algorithm"],
                "calibrated": True,
                "artifactKey": "retainiq_baseline_v1.joblib",
                "optimalThreshold": comp["optimal_threshold"],
                "isActive": True,
                "trainedAt": comp["trained_at"],
            }
        )

    existing_eval = await db["modelEvaluations"].find_one({"modelVersion": version_tag})
    if not existing_eval:
        await db["modelEvaluations"].insert_one(
            {
                "modelVersion": version_tag,
                "selectedAlgorithm": comp["selected_algorithm"],
                "models": comp["models"],
                "metricsAtOptimal": eval_rep.get("metrics_at_optimal_threshold", {}),
                "calibrationCurve": eval_rep.get("calibration_curve", []),
                "prCurve": eval_rep.get("pr_curve", []),
                "permutationImportance": eval_rep.get("permutation_importance", []),
                "thresholdCurve": thresh_rep.get("curve", []),
            }
        )


async def seed_demo_workspace(db, organization_id: str, limit: int = 150) -> int:
    """Populate a workspace with balanced IBM Telco sample records and calibrated risk scores."""
    existing_count = await db["customers"].count_documents({"organizationId": organization_id})
    if existing_count > 0 or not DATA_CSV_PATH.exists():
        return 0

    await ensure_model_registry_seeded(db)

    raw_df = pd.read_csv(DATA_CSV_PATH)
    churn_yes = raw_df[raw_df["Churn"] == "Yes"].head(max(limit // 3, 1))
    churn_no = raw_df[raw_df["Churn"] == "No"].head(max(limit - len(churn_yes), 1))
    sample_df = pd.concat([churn_yes, churn_no], ignore_index=True)

    bundle = get_model_bundle()
    threshold = float(bundle["optimal_threshold"]) if bundle else 0.35
    model_version = bundle["model_version"] if bundle else "retainiq_baseline_v1"

    probs = (
        bundle["pipeline"].predict_proba(engineer_customer_features(sample_df))[:, 1]
        if bundle
        else [0.25] * len(sample_df)
    )

    now = datetime.now(timezone.utc)
    customer_docs = []
    prediction_docs = []
    high_risk_ids = []

    for row, prob in zip(sample_df.to_dict(orient="records"), probs):
        cust_oid = ObjectId()
        prob_val = round(float(prob), 4)
        tier = assign_risk_tier(prob_val, threshold)
        monthly = float(row["MonthlyCharges"])
        total_raw = pd.to_numeric(row["TotalCharges"], errors="coerce")
        total_val = None if pd.isna(total_raw) else float(total_raw)
        tenure = int(row["tenure"])
        ltv = estimate_ltv(monthly, tenure, str(row["Contract"]))
        rev_at_risk = round(ltv * prob_val, 2)

        customer_docs.append(
            {
                "_id": cust_oid,
                "organizationId": organization_id,
                "externalCustomerId": str(row["customerID"]),
                "gender": str(row["gender"]),
                "seniorCitizen": int(row["SeniorCitizen"]),
                "partner": str(row["Partner"]),
                "dependents": str(row["Dependents"]),
                "tenureMonths": tenure,
                "contract": str(row["Contract"]),
                "paperlessBilling": str(row["PaperlessBilling"]),
                "paymentMethod": str(row["PaymentMethod"]),
                "monthlyCharges": monthly,
                "totalCharges": total_val,
                "services": {
                    "phoneService": str(row["PhoneService"]),
                    "multipleLines": str(row["MultipleLines"]),
                    "internetService": str(row["InternetService"]),
                    "onlineSecurity": str(row["OnlineSecurity"]),
                    "onlineBackup": str(row["OnlineBackup"]),
                    "deviceProtection": str(row["DeviceProtection"]),
                    "techSupport": str(row["TechSupport"]),
                    "streamingTV": str(row["StreamingTV"]),
                    "streamingMovies": str(row["StreamingMovies"]),
                },
                "estimatedLtv": ltv,
                "latestRiskTier": tier.value,
                "latestChurnProb": prob_val,
                "actualChurned": row["Churn"] == "Yes",
                "createdAt": now,
            }
        )

        prediction_docs.append(
            {
                "_id": ObjectId(),
                "organizationId": organization_id,
                "customerId": str(cust_oid),
                "modelVersion": model_version,
                "churnProbability": prob_val,
                "thresholdUsed": threshold,
                "predictedChurn": prob_val >= threshold,
                "riskTier": tier.value,
                "estimatedLtv": ltv,
                "revenueAtRisk": rev_at_risk,
                "topDrivers": [],
                "scoredAt": now,
            }
        )
        if tier.value in ("critical", "high") and len(high_risk_ids) < 25:
            high_risk_ids.append(str(cust_oid))

    if customer_docs:
        await db["customers"].insert_many(customer_docs)
    if prediction_docs:
        await db["predictions"].insert_many(prediction_docs)

    await db["retentionCampaigns"].insert_one(
        {
            "_id": ObjectId(),
            "organizationId": organization_id,
            "name": "Q4 Month-to-Month Fiber Lock-In",
            "targetSegment": "High-Risk Month-to-Month Fiber",
            "offerType": "1-Year Contract + Complimentary TechSupport (3 Months)",
            "targetCustomerIds": high_risk_ids,
            "interventionCostPerUser": DEFAULT_COST_CONFIG["intervention_cost"],
            "status": CampaignStatus.ACTIVE.value,
            "savedCount": 0,
            "estimatedNetSavings": round(len(high_risk_ids) * 1350.0, 2),
            "createdAt": now,
            "updatedAt": now,
        }
    )

    return len(customer_docs)
