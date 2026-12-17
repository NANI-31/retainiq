"""Tenant-scoped churn KPIs, cohort retention matrix, segmentation, and drift routes."""

from bson import ObjectId
from fastapi import APIRouter, Depends
import pandas as pd

from app.api.deps import get_current_user, get_database
from app.core.constants import CampaignStatus, RiskTier
from app.ml.drift import compute_drift_report
from app.ml.predictor import customer_doc_to_feature_row
from app.schemas.analytics import CohortCellOut, OverviewKpisOut, SegmentSummaryOut

router = APIRouter(prefix="/analytics", tags=["analytics"])

TENURE_BUCKETS = ["0-6m", "7-12m", "13-24m", "25-48m", "49m+"]
CONTRACT_ORDER = ["Month-to-month", "One year", "Two year"]


def _bucket_label(tenure: int) -> str:
    if tenure <= 6:
        return "0-6m"
    if tenure <= 12:
        return "7-12m"
    if tenure <= 24:
        return "13-24m"
    if tenure <= 48:
        return "25-48m"
    return "49m+"


@router.get("/overview", response_model=OverviewKpisOut)
async def get_analytics_overview(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """Aggregate organization-scoped churn KPIs, risk tier breakdown, and revenue at risk."""
    org_id = current_user["organizationId"]
    org_doc = await db["organizations"].find_one({"_id": ObjectId(org_id)})
    threshold = float(org_doc.get("decisionThreshold", 0.35)) if org_doc else 0.35
    model_version = org_doc.get("activeModelVersion", "retainiq_baseline_v1") if org_doc else "retainiq_baseline_v1"

    customers = await db["customers"].find({"organizationId": org_id}).to_list(length=10000)
    active_campaigns = await db["retentionCampaigns"].count_documents(
        {"organizationId": org_id, "status": CampaignStatus.ACTIVE.value}
    )

    tier_counts = {tier.value: 0 for tier in RiskTier}
    total_ltv = 0.0
    revenue_at_risk = 0.0
    prob_sum = 0.0
    predicted_churn_count = 0

    for doc in customers:
        prob = float(doc.get("latestChurnProb") or 0.0)
        ltv = float(doc.get("estimatedLtv") or 0.0)
        tier = doc.get("latestRiskTier") or RiskTier.LOW.value
        if tier in tier_counts:
            tier_counts[tier] += 1
        prob_sum += prob
        total_ltv += ltv
        revenue_at_risk += ltv * prob
        if prob >= threshold:
            predicted_churn_count += 1

    total = len(customers)
    return OverviewKpisOut(
        total_customers=total,
        high_critical_count=tier_counts["critical"] + tier_counts["high"],
        predicted_churn_count=predicted_churn_count,
        predicted_churn_rate=round((predicted_churn_count / total) * 100, 2) if total else 0.0,
        avg_churn_probability=round(prob_sum / total, 4) if total else 0.0,
        total_ltv=round(total_ltv, 2),
        revenue_at_risk=round(revenue_at_risk, 2),
        active_campaigns=active_campaigns,
        active_model_version=model_version,
        decision_threshold=threshold,
        risk_tier_counts=tier_counts,
    )


@router.get("/cohorts", response_model=list[CohortCellOut])
async def get_cohort_matrix(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """Compute tenure-bucket x contract retention rates and revenue at risk."""
    org_id = current_user["organizationId"]
    customers = await db["customers"].find({"organizationId": org_id}).to_list(length=10000)

    buckets: dict[tuple[str, str], list[dict]] = {
        (tb, contract): [] for tb in TENURE_BUCKETS for contract in CONTRACT_ORDER
    }
    for doc in customers:
        tb = _bucket_label(int(doc.get("tenureMonths") or 0))
        contract = str(doc.get("contract") or "Month-to-month")
        if (tb, contract) in buckets:
            buckets[(tb, contract)].append(doc)

    cells: list[CohortCellOut] = []
    for tb in TENURE_BUCKETS:
        for contract in CONTRACT_ORDER:
            group = buckets[(tb, contract)]
            if not group:
                cells.append(
                    CohortCellOut(
                        tenure_bucket=tb,
                        contract=contract,
                        customer_count=0,
                        avg_churn_prob=0.0,
                        retention_rate=100.0,
                        revenue_at_risk=0.0,
                    )
                )
                continue
            avg_prob = sum(float(d.get("latestChurnProb") or 0.0) for d in group) / len(group)
            rev_risk = sum(float(d.get("estimatedLtv") or 0.0) * float(d.get("latestChurnProb") or 0.0) for d in group)
            cells.append(
                CohortCellOut(
                    tenure_bucket=tb,
                    contract=contract,
                    customer_count=len(group),
                    avg_churn_prob=round(avg_prob, 4),
                    retention_rate=round((1.0 - avg_prob) * 100.0, 2),
                    revenue_at_risk=round(rev_risk, 2),
                )
            )
    return cells


@router.get("/segments", response_model=list[SegmentSummaryOut])
async def get_customer_segments(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """Evaluate actionable behavioral retention segments across tenant customers."""
    org_id = current_user["organizationId"]
    customers = await db["customers"].find({"organizationId": org_id}).to_list(length=10000)
    total = max(len(customers), 1)

    definitions = [
        (
            "High-Risk Month-to-Month Fiber",
            "Month-to-month subscribers on Fiber optic internet",
            lambda d: d.get("contract") == "Month-to-month"
            and (d.get("services") or {}).get("internetService") == "Fiber optic",
        ),
        (
            "Early-Tenure Unprotected",
            "Accounts in first 6 months lacking TechSupport or OnlineSecurity",
            lambda d: int(d.get("tenureMonths") or 0) <= 6
            and (
                (d.get("services") or {}).get("techSupport") == "No"
                or (d.get("services") or {}).get("onlineSecurity") == "No"
            ),
        ),
        (
            "Electronic Check High-Billers",
            "Electronic check payers with monthly charges >= ₹700",
            lambda d: d.get("paymentMethod") == "Electronic check"
            and float(d.get("monthlyCharges") or 0.0) >= 700.0,
        ),
        (
            "Loyal Multi-Year Core",
            "One-year or two-year contract holders with 24+ months tenure",
            lambda d: d.get("contract") in ("One year", "Two year")
            and int(d.get("tenureMonths") or 0) >= 24,
        ),
    ]

    summaries: list[SegmentSummaryOut] = []
    for name, desc, predicate in definitions:
        matched = [d for d in customers if predicate(d)]
        count = len(matched)
        avg_prob = sum(float(d.get("latestChurnProb") or 0.0) for d in matched) / count if count else 0.0
        rev_risk = sum(float(d.get("estimatedLtv") or 0.0) * float(d.get("latestChurnProb") or 0.0) for d in matched)
        summaries.append(
            SegmentSummaryOut(
                name=name,
                description=desc,
                customer_count=count,
                avg_churn_prob=round(avg_prob, 4),
                total_revenue_at_risk=round(rev_risk, 2),
                share_pct=round((count / total) * 100.0, 2) if customers else 0.0,
            )
        )

    return summaries


@router.get("/drift")
async def get_drift_diagnostics(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """Compare live organization feature & probability distributions against training baseline."""
    org_id = current_user["organizationId"]
    customers = await db["customers"].find({"organizationId": org_id}).to_list(length=5000)
    if not customers:
        return {"status": "no_data", "sample_size": 0, "overall_status": "stable", "features": [], "prediction_drift": None}

    raw_rows = [customer_doc_to_feature_row(c) for c in customers]
    live_probs = [float(c.get("latestChurnProb") or 0.0) for c in customers]
    return compute_drift_report(pd.DataFrame(raw_rows), live_probs)
