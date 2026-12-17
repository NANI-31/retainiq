"""Model registry, evaluation curves, and live cost-sensitive threshold optimization routes."""

from datetime import datetime, timezone
import json

from bson import ObjectId
from fastapi import APIRouter, Depends
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from app.api.deps import get_current_user, get_database, require_roles
from app.core.constants import DEFAULT_COST_CONFIG, Role, TARGET_COLUMN, assign_risk_tier
from app.ml.features import engineer_customer_features
from app.ml.preprocessing import evaluate_threshold_economics
from app.ml.registry import SERVER_ROOT, get_model_bundle
from app.schemas.analytics import ThresholdActivateRequest, ThresholdEconomicsConfig
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/models", tags=["models"])

ARTIFACTS_DIR = SERVER_ROOT / "artifacts"
DATA_CSV_PATH = SERVER_ROOT.parent / "data" / "telco_customer_churn.csv"
_cached_eval_arrays: tuple[np.ndarray, np.ndarray] | None = None


def _read_artifact_json(filename: str) -> dict:
    path = ARTIFACTS_DIR / filename
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


async def _get_eval_arrays(db, organization_id: str) -> tuple[np.ndarray, np.ndarray]:
    """Load cached held-out test labels & model probabilities (or fall back to org labeled rows)."""
    global _cached_eval_arrays
    bundle = get_model_bundle()

    if _cached_eval_arrays is not None:
        return _cached_eval_arrays

    if bundle is not None and DATA_CSV_PATH.exists():
        raw_df = pd.read_csv(DATA_CSV_PATH)
        y = (raw_df[TARGET_COLUMN] == "Yes").astype(int)
        X_all = engineer_customer_features(raw_df)
        _, X_test, _, y_test = train_test_split(X_all, y, test_size=0.20, stratify=y, random_state=42)
        probs = bundle["pipeline"].predict_proba(X_test)[:, 1]
        _cached_eval_arrays = (y_test.to_numpy(), probs)
        return _cached_eval_arrays

    labeled = await db["customers"].find(
        {"organizationId": organization_id, "actualChurned": {"$in": [True, False]}}
    ).to_list(length=5000)
    if labeled:
        y_arr = np.array([1 if d.get("actualChurned") else 0 for d in labeled], dtype=int)
        p_arr = np.array([float(d.get("latestChurnProb") or 0.0) for d in labeled], dtype=float)
        return y_arr, p_arr

    return np.array([1, 0]), np.array([0.75, 0.25])


@router.get("")
async def get_models_workbench(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """Return model comparison table, evaluation curves, and active org threshold config."""
    org_id = current_user["organizationId"]
    org_doc = await db["organizations"].find_one({"_id": ObjectId(org_id)})

    comp = _read_artifact_json("model_comparison.json")
    eval_rep = _read_artifact_json("evaluation_report.json")
    thresh_rep = _read_artifact_json("threshold_curve.json")

    return {
        "active_model_version": org_doc.get("activeModelVersion", "retainiq_baseline_v1") if org_doc else "retainiq_baseline_v1",
        "decision_threshold": float(org_doc.get("decisionThreshold", 0.35)) if org_doc else 0.35,
        "cost_config": org_doc.get("costConfig", DEFAULT_COST_CONFIG) if org_doc else DEFAULT_COST_CONFIG,
        "comparison": comp,
        "evaluation": eval_rep,
        "threshold_economics": thresh_rep,
    }


@router.post("/threshold-simulate")
async def simulate_threshold_economics(
    payload: ThresholdEconomicsConfig,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """Recompute the Expected Net Retention Savings curve for custom business cost inputs."""
    y_true, y_prob = await _get_eval_arrays(db, current_user["organizationId"])
    return evaluate_threshold_economics(
        y_true=y_true,
        y_prob=y_prob,
        fn_cost=payload.fn_cost,
        fp_cost=payload.fp_cost,
        intervention_cost=payload.intervention_cost,
        save_rate=payload.save_rate,
    )


@router.patch("/threshold")
async def activate_org_threshold(
    payload: ThresholdActivateRequest,
    current_user: dict = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
    db=Depends(get_database),
):
    """Persist the organization's decision threshold and re-tier existing customer risk labels."""
    org_id = current_user["organizationId"]
    org_doc = await db["organizations"].find_one({"_id": ObjectId(org_id)})
    cost_cfg = dict((org_doc or {}).get("costConfig") or DEFAULT_COST_CONFIG)

    for key in ("fn_cost", "fp_cost", "intervention_cost", "save_rate"):
        val = getattr(payload, key)
        if val is not None:
            cost_cfg[key] = val

    now = datetime.now(timezone.utc)
    await db["organizations"].update_one(
        {"_id": ObjectId(org_id)},
        {
            "$set": {
                "decisionThreshold": payload.decision_threshold,
                "costConfig": cost_cfg,
                "updatedAt": now,
            }
        },
    )

    customers = await db["customers"].find({"organizationId": org_id}).to_list(length=10000)
    updated_count = 0
    for doc in customers:
        prob = doc.get("latestChurnProb")
        if prob is None:
            continue
        new_tier = assign_risk_tier(float(prob), payload.decision_threshold).value
        if doc.get("latestRiskTier") != new_tier:
            await db["customers"].update_one(
                {"_id": doc["_id"], "organizationId": org_id},
                {"$set": {"latestRiskTier": new_tier, "updatedAt": now}},
            )
            updated_count += 1

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        action="models.threshold_update",
        resource_type="organization",
        resource_id=org_id,
        metadata={
            "decision_threshold": payload.decision_threshold,
            "cost_config": cost_cfg,
            "re_tiered_customers": updated_count,
        },
    )

    return {
        "decision_threshold": payload.decision_threshold,
        "cost_config": cost_cfg,
        "re_tiered_customers": updated_count,
    }
