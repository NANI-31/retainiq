"""Async batch scoring service tracking progress inside MongoDB scoringJobs."""

from datetime import datetime, timezone

from bson import ObjectId

from app.core.constants import JobStatus
from app.ml.predictor import customer_doc_to_feature_row, score_feature_rows


async def create_scoring_job(db, *, organization_id: str, job_type: str, total_rows: int) -> dict:
    """Insert a queued scoringJob document."""
    now = datetime.now(timezone.utc)
    job_oid = ObjectId()
    doc = {
        "_id": job_oid,
        "organizationId": organization_id,
        "jobType": job_type,
        "status": JobStatus.QUEUED.value,
        "totalRows": total_rows,
        "processedRows": 0,
        "progress": 0,
        "errorMessage": None,
        "createdAt": now,
        "updatedAt": now,
    }
    await db["scoringJobs"].insert_one(doc)
    return doc


async def run_batch_scoring_job(
    db,
    *,
    job_id: str,
    organization_id: str,
    customer_ids: list[str] | None = None,
    batch_size: int = 250,
) -> None:
    """Score org customers in chunks inside FastAPI BackgroundTasks and persist predictions."""
    job_oid = ObjectId(job_id)
    now = datetime.now(timezone.utc)

    try:
        org_doc = await db["organizations"].find_one({"_id": ObjectId(organization_id)})
        threshold = float(org_doc.get("decisionThreshold", 0.35)) if org_doc else None

        query: dict = {"organizationId": organization_id}
        if customer_ids:
            query["_id"] = {"$in": [ObjectId(cid) for cid in customer_ids if ObjectId.is_valid(cid)]}

        customers = await db["customers"].find(query).to_list(length=10000)
        total = len(customers)
        await db["scoringJobs"].update_one(
            {"_id": job_oid, "organizationId": organization_id},
            {
                "$set": {
                    "status": JobStatus.RUNNING.value,
                    "totalRows": total,
                    "processedRows": 0,
                    "progress": 5 if total > 0 else 100,
                    "updatedAt": now,
                }
            },
        )

        if total == 0:
            await db["scoringJobs"].update_one(
                {"_id": job_oid, "organizationId": organization_id},
                {"$set": {"status": JobStatus.COMPLETED.value, "progress": 100, "updatedAt": datetime.now(timezone.utc)}},
            )
            return

        processed = 0
        for start in range(0, total, batch_size):
            chunk = customers[start : start + batch_size]
            feature_rows = [customer_doc_to_feature_row(c) for c in chunk]
            scored = score_feature_rows(feature_rows, threshold=threshold, include_drivers=False)

            scored_at = datetime.now(timezone.utc)
            prediction_docs = []
            for cust_doc, pred in zip(chunk, scored):
                prediction_docs.append(
                    {
                        "_id": ObjectId(),
                        "organizationId": organization_id,
                        "customerId": str(cust_doc["_id"]),
                        "modelVersion": pred["model_version"],
                        "churnProbability": pred["churn_probability"],
                        "thresholdUsed": pred["threshold_used"],
                        "predictedChurn": pred["predicted_churn"],
                        "riskTier": pred["risk_tier"].value,
                        "estimatedLtv": pred["estimated_ltv"],
                        "revenueAtRisk": pred["revenue_at_risk"],
                        "topDrivers": [],
                        "scoredAt": scored_at,
                    }
                )
                await db["customers"].update_one(
                    {"_id": cust_doc["_id"], "organizationId": organization_id},
                    {
                        "$set": {
                            "latestChurnProb": pred["churn_probability"],
                            "latestRiskTier": pred["risk_tier"].value,
                            "estimatedLtv": pred["estimated_ltv"],
                            "updatedAt": scored_at,
                        }
                    },
                )

            if prediction_docs:
                await db["predictions"].insert_many(prediction_docs)

            processed += len(chunk)
            pct = min(int((processed / total) * 100), 99 if processed < total else 100)
            await db["scoringJobs"].update_one(
                {"_id": job_oid, "organizationId": organization_id},
                {"$set": {"processedRows": processed, "progress": pct, "updatedAt": scored_at}},
            )

        await db["scoringJobs"].update_one(
            {"_id": job_oid, "organizationId": organization_id},
            {
                "$set": {
                    "status": JobStatus.COMPLETED.value,
                    "processedRows": total,
                    "progress": 100,
                    "updatedAt": datetime.now(timezone.utc),
                }
            },
        )
    except Exception as exc:
        await db["scoringJobs"].update_one(
            {"_id": job_oid, "organizationId": organization_id},
            {
                "$set": {
                    "status": JobStatus.FAILED.value,
                    "errorMessage": str(exc)[:400],
                    "updatedAt": datetime.now(timezone.utc),
                }
            },
        )
