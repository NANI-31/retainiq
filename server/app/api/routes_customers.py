"""Tenant-scoped customer listing, detail inspection, single creation, and CSV batch upload."""

from datetime import datetime, timezone
import re

from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status

from app.api.deps import find_tenant_record_or_404, get_current_user, get_database, require_roles
from app.core.constants import RiskTier, Role
from app.ml.features import normalize_customer_frame
from app.ml.predictor import customer_doc_to_feature_row, score_feature_rows
from app.schemas.customer import (
    CsvUploadResponse,
    CustomerFeaturesIn,
    CustomerListOut,
    CustomerOut,
    CustomerServicesOut,
)
from app.services.audit_service import record_audit_log
from app.services.batch_scoring_service import create_scoring_job, run_batch_scoring_job
from app.services.ingestion_service import build_customer_document, ingest_csv_bytes

router = APIRouter(prefix="/customers", tags=["customers"])


def _serialize_customer(doc: dict) -> CustomerOut:
    svc = doc.get("services") or {}
    tier_raw = doc.get("latestRiskTier")
    return CustomerOut(
        id=str(doc["_id"]),
        organization_id=doc["organizationId"],
        external_customer_id=doc["externalCustomerId"],
        gender=doc.get("gender", "Female"),
        senior_citizen=int(doc.get("seniorCitizen", 0)),
        partner=doc.get("partner", "No"),
        dependents=doc.get("dependents", "No"),
        tenure_months=int(doc.get("tenureMonths", 0)),
        contract=doc.get("contract", "Month-to-month"),
        paperless_billing=doc.get("paperlessBilling", "Yes"),
        payment_method=doc.get("paymentMethod", "Electronic check"),
        monthly_charges=float(doc.get("monthlyCharges", 0.0)),
        total_charges=doc.get("totalCharges"),
        services=CustomerServicesOut(
            phone_service=svc.get("phoneService", "Yes"),
            multiple_lines=svc.get("multipleLines", "No"),
            internet_service=svc.get("internetService", "DSL"),
            online_security=svc.get("onlineSecurity", "No"),
            online_backup=svc.get("onlineBackup", "No"),
            device_protection=svc.get("deviceProtection", "No"),
            tech_support=svc.get("techSupport", "No"),
            streaming_tv=svc.get("streamingTV", "No"),
            streaming_movies=svc.get("streamingMovies", "No"),
        ),
        estimated_ltv=float(doc.get("estimatedLtv", 0.0)),
        latest_churn_prob=doc.get("latestChurnProb"),
        latest_risk_tier=RiskTier(tier_raw) if tier_raw else None,
        actual_churned=doc.get("actualChurned"),
        created_at=doc["createdAt"],
    )


@router.get("", response_model=CustomerListOut)
async def list_customers(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    risk_tier: RiskTier | None = None,
    contract: str | None = None,
    search: str | None = None,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """List tenant-scoped customers with filtering and risk-ordered pagination."""
    query: dict = {"organizationId": current_user["organizationId"]}
    if risk_tier:
        query["latestRiskTier"] = risk_tier.value
    if contract:
        query["contract"] = contract
    if search and search.strip():
        pattern = re.compile(re.escape(search.strip()), re.IGNORECASE)
        query["externalCustomerId"] = {"$regex": pattern}

    total = await db["customers"].count_documents(query)
    skip = (page - 1) * page_size
    docs = (
        await db["customers"]
        .find(query)
        .sort("latestChurnProb", -1)
        .skip(skip)
        .limit(page_size)
        .to_list(length=page_size)
    )
    return CustomerListOut(
        items=[_serialize_customer(d) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{customer_id}")
async def get_customer_detail(
    customer_id: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """Return a customer profile alongside live ML drivers and retention recommendations."""
    cust_doc = await find_tenant_record_or_404(
        db,
        "customers",
        customer_id,
        current_user["organizationId"],
        label="customer",
    )
    org_doc = await db["organizations"].find_one({"_id": ObjectId(current_user["organizationId"])})
    threshold = float(org_doc.get("decisionThreshold", 0.35)) if org_doc else None

    feature_row = customer_doc_to_feature_row(cust_doc)
    scored = score_feature_rows([feature_row], threshold=threshold, include_drivers=True)[0]
    scored["customer_id"] = str(cust_doc["_id"])

    return {
        "customer": _serialize_customer(cust_doc),
        "prediction": scored,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_and_score_customer(
    payload: CustomerFeaturesIn,
    current_user: dict = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
    db=Depends(get_database),
):
    """Create or update a single customer record and score churn risk immediately."""
    import pandas as pd

    org_id = current_user["organizationId"]
    norm_row = normalize_customer_frame(pd.DataFrame([payload.model_dump()])).to_dict(orient="records")[0]
    now = datetime.now(timezone.utc)
    doc_fields = build_customer_document(norm_row, org_id, now)

    org_doc = await db["organizations"].find_one({"_id": ObjectId(org_id)})
    threshold = float(org_doc.get("decisionThreshold", 0.35)) if org_doc else None

    scored = score_feature_rows([norm_row], threshold=threshold, include_drivers=True)[0]
    doc_fields["latestChurnProb"] = scored["churn_probability"]
    doc_fields["latestRiskTier"] = scored["risk_tier"].value

    existing = await db["customers"].find_one(
        {"organizationId": org_id, "externalCustomerId": doc_fields["externalCustomerId"]}
    )
    if existing:
        await db["customers"].update_one(
            {"_id": existing["_id"], "organizationId": org_id},
            {"$set": doc_fields},
        )
        cust_oid = existing["_id"]
        doc_fields["_id"] = cust_oid
        doc_fields["createdAt"] = existing["createdAt"]
    else:
        cust_oid = ObjectId()
        doc_fields["_id"] = cust_oid
        doc_fields["createdAt"] = now
        await db["customers"].insert_one(doc_fields)

    cust_id = str(cust_oid)
    scored["customer_id"] = cust_id
    await db["predictions"].insert_one(
        {
            "_id": ObjectId(),
            "organizationId": org_id,
            "customerId": cust_id,
            "modelVersion": scored["model_version"],
            "churnProbability": scored["churn_probability"],
            "thresholdUsed": scored["threshold_used"],
            "predictedChurn": scored["predicted_churn"],
            "riskTier": scored["risk_tier"].value,
            "estimatedLtv": scored["estimated_ltv"],
            "revenueAtRisk": scored["revenue_at_risk"],
            "topDrivers": scored["top_drivers"],
            "scoredAt": now,
        }
    )

    return {
        "customer": _serialize_customer(doc_fields),
        "prediction": scored,
    }


@router.post("/upload-csv", response_model=CsvUploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_customers_csv(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: dict = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
    db=Depends(get_database),
):
    """Ingest a customer CSV batch, archive to storage, and schedule async scoring."""
    filename = file.filename or "customers.csv"
    if not filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .csv files are supported for customer batch ingestion.",
        )

    raw_bytes = await file.read()
    org_id = current_user["organizationId"]
    ingest_res = await ingest_csv_bytes(
        db,
        organization_id=org_id,
        filename=filename,
        raw_bytes=raw_bytes,
    )

    job_doc = await create_scoring_job(
        db,
        organization_id=org_id,
        job_type="csv_ingest_score",
        total_rows=ingest_res["rows_ingested"],
    )
    job_id = str(job_doc["_id"])

    background_tasks.add_task(
        run_batch_scoring_job,
        db,
        job_id=job_id,
        organization_id=org_id,
        customer_ids=ingest_res["customer_ids"],
    )

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        action="customers.upload_csv",
        resource_type="scoringJob",
        resource_id=job_id,
        metadata={
            "filename": filename,
            "rows_ingested": ingest_res["rows_ingested"],
            "storage_key": ingest_res["storage_key"],
        },
    )

    return CsvUploadResponse(
        job_id=job_id,
        storage_key=ingest_res["storage_key"],
        storage_backend=ingest_res["storage_backend"],
        rows_ingested=ingest_res["rows_ingested"],
        status=job_doc["status"],
    )
