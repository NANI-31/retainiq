"""Churn scoring, counterfactual What-If simulator, and async batch job status routes."""

from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from app.api.deps import find_tenant_record_or_404, get_current_user, get_database, require_roles
from app.core.constants import JobStatus, Role
from app.ml.predictor import apply_what_if_overrides, customer_doc_to_feature_row, score_feature_rows
from app.schemas.prediction import (
    ChurnPredictionOut,
    ScoreRequest,
    ScoringJobOut,
    WhatIfRequest,
    WhatIfResponse,
)
from app.services.batch_scoring_service import create_scoring_job, run_batch_scoring_job

router = APIRouter(tags=["predictions"])


def _serialize_job(doc: dict) -> ScoringJobOut:
    return ScoringJobOut(
        id=str(doc["_id"]),
        organization_id=doc["organizationId"],
        job_type=doc["jobType"],
        status=JobStatus(doc["status"]),
        total_rows=int(doc.get("totalRows", 0)),
        processed_rows=int(doc.get("processedRows", 0)),
        progress=int(doc.get("progress", 0)),
        error_message=doc.get("errorMessage"),
        created_at=doc["createdAt"],
        updated_at=doc.get("updatedAt"),
    )


async def _get_org_threshold(db, organization_id: str) -> float | None:
    org_doc = await db["organizations"].find_one({"_id": ObjectId(organization_id)})
    return float(org_doc.get("decisionThreshold", 0.35)) if org_doc else None


@router.post("/predictions/score", response_model=ChurnPredictionOut)
async def score_single_customer(
    payload: ScoreRequest,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """Score an existing tenant customer or ad-hoc feature payload with drivers."""
    org_id = current_user["organizationId"]
    threshold = await _get_org_threshold(db, org_id)

    cust_doc = None
    if payload.customer_id:
        cust_doc = await find_tenant_record_or_404(
            db, "customers", payload.customer_id, org_id, label="customer"
        )
        row = customer_doc_to_feature_row(cust_doc)
    elif payload.features:
        row = payload.features.model_dump()
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide either customer_id or features.",
        )

    result = score_feature_rows([row], threshold=threshold, include_drivers=True)[0]

    if cust_doc is not None and payload.persist:
        now = datetime.now(timezone.utc)
        cust_id = str(cust_doc["_id"])
        result["customer_id"] = cust_id
        await db["predictions"].insert_one(
            {
                "_id": ObjectId(),
                "organizationId": org_id,
                "customerId": cust_id,
                "modelVersion": result["model_version"],
                "churnProbability": result["churn_probability"],
                "thresholdUsed": result["threshold_used"],
                "predictedChurn": result["predicted_churn"],
                "riskTier": result["risk_tier"].value,
                "estimatedLtv": result["estimated_ltv"],
                "revenueAtRisk": result["revenue_at_risk"],
                "topDrivers": result["top_drivers"],
                "scoredAt": now,
            }
        )
        await db["customers"].update_one(
            {"_id": cust_doc["_id"], "organizationId": org_id},
            {
                "$set": {
                    "latestChurnProb": result["churn_probability"],
                    "latestRiskTier": result["risk_tier"].value,
                    "estimatedLtv": result["estimated_ltv"],
                    "updatedAt": now,
                }
            },
        )

    return ChurnPredictionOut(**result)


@router.post("/predictions/what-if", response_model=WhatIfResponse)
async def simulate_what_if_intervention(
    payload: WhatIfRequest,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """Simulate counterfactual retention interventions on an existing tenant customer."""
    org_id = current_user["organizationId"]
    cust_doc = await find_tenant_record_or_404(
        db, "customers", payload.customer_id, org_id, label="customer"
    )
    threshold = await _get_org_threshold(db, org_id)

    base_row = customer_doc_to_feature_row(cust_doc)
    sim_row, applied = apply_what_if_overrides(base_row, payload.overrides)
    if not applied:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No valid customer feature overrides were provided.",
        )

    baseline = score_feature_rows([base_row], threshold=threshold, include_drivers=False)[0]
    simulated = score_feature_rows([sim_row], threshold=threshold, include_drivers=True)[0]

    delta_prob = round(simulated["churn_probability"] - baseline["churn_probability"], 4)
    rev_saved = round(baseline["revenue_at_risk"] - simulated["revenue_at_risk"], 2)

    return WhatIfResponse(
        customer_id=str(cust_doc["_id"]),
        model_version=simulated["model_version"],
        threshold_used=simulated["threshold_used"],
        baseline_probability=baseline["churn_probability"],
        simulated_probability=simulated["churn_probability"],
        delta_probability=delta_prob,
        baseline_risk_tier=baseline["risk_tier"],
        simulated_risk_tier=simulated["risk_tier"],
        baseline_revenue_at_risk=baseline["revenue_at_risk"],
        simulated_revenue_at_risk=simulated["revenue_at_risk"],
        expected_revenue_saved=rev_saved,
        applied_overrides=applied,
        simulated_drivers=simulated["top_drivers"],
        recommended_actions=simulated["recommended_actions"],
    )


@router.post("/predictions/batch", response_model=ScoringJobOut, status_code=status.HTTP_202_ACCEPTED)
async def trigger_batch_rescore(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
    db=Depends(get_database),
):
    """Re-score all customers in the organization asynchronously via BackgroundTasks."""
    org_id = current_user["organizationId"]
    total = await db["customers"].count_documents({"organizationId": org_id})
    job_doc = await create_scoring_job(db, organization_id=org_id, job_type="batch_rescore", total_rows=total)
    background_tasks.add_task(
        run_batch_scoring_job,
        db,
        job_id=str(job_doc["_id"]),
        organization_id=org_id,
    )
    return _serialize_job(job_doc)


@router.get("/jobs/{job_id}", response_model=ScoringJobOut)
async def get_scoring_job_status(
    job_id: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """Poll progress of a tenant-scoped CSV ingestion or batch scoring job."""
    job_doc = await find_tenant_record_or_404(
        db, "scoringJobs", job_id, current_user["organizationId"], label="scoring job"
    )
    return _serialize_job(job_doc)
