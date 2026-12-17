"""CSV validation, R2/local archiving, and MongoDB customer upsert service."""

from datetime import datetime, timezone
import io
import uuid

from bson import ObjectId
from fastapi import HTTPException, status
import pandas as pd

from app.core.storage import storage_adapter
from app.ml.features import normalize_customer_frame
from app.ml.predictor import estimate_ltv

REQUIRED_CANONICAL_COLUMNS = {"customerID", "tenure", "Contract", "MonthlyCharges"}
MAX_CSV_ROWS = 10000


def build_customer_document(row: dict, organization_id: str, now: datetime) -> dict:
    """Build a canonical MongoDB customers document from normalized Telco/API fields."""
    tenure = int(row.get("tenure") or 0)
    monthly = float(row.get("MonthlyCharges") or 0.0)
    contract = str(row.get("Contract") or "Month-to-month")
    total_val = row.get("TotalCharges")
    total_clean = None if pd.isna(total_val) else float(total_val)

    return {
        "organizationId": organization_id,
        "externalCustomerId": str(row["customerID"]),
        "gender": str(row.get("gender") or "Female"),
        "seniorCitizen": int(row.get("SeniorCitizen") or 0),
        "partner": str(row.get("Partner") or "No"),
        "dependents": str(row.get("Dependents") or "No"),
        "tenureMonths": tenure,
        "contract": contract,
        "paperlessBilling": str(row.get("PaperlessBilling") or "Yes"),
        "paymentMethod": str(row.get("PaymentMethod") or "Electronic check"),
        "monthlyCharges": monthly,
        "totalCharges": total_clean,
        "services": {
            "phoneService": str(row.get("PhoneService") or "Yes"),
            "multipleLines": str(row.get("MultipleLines") or "No"),
            "internetService": str(row.get("InternetService") or "DSL"),
            "onlineSecurity": str(row.get("OnlineSecurity") or "No"),
            "onlineBackup": str(row.get("OnlineBackup") or "No"),
            "deviceProtection": str(row.get("DeviceProtection") or "No"),
            "techSupport": str(row.get("TechSupport") or "No"),
            "streamingTV": str(row.get("StreamingTV") or "No"),
            "streamingMovies": str(row.get("StreamingMovies") or "No"),
        },
        "estimatedLtv": estimate_ltv(monthly, tenure, contract),
        "actualChurned": (str(row["Churn"]) == "Yes") if "Churn" in row and pd.notna(row["Churn"]) else None,
        "updatedAt": now,
    }


async def ingest_csv_bytes(
    db,
    *,
    organization_id: str,
    filename: str,
    raw_bytes: bytes,
) -> dict:
    """Validate an uploaded customer CSV, archive it, and upsert tenant-scoped records."""
    if not raw_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded CSV file is empty.")

    try:
        raw_df = pd.read_csv(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to parse CSV file: {exc}",
        )

    if raw_df.empty:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded CSV has no rows.")
    if len(raw_df) > MAX_CSV_ROWS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"CSV exceeds maximum batch limit of {MAX_CSV_ROWS} rows.",
        )

    norm_df = normalize_customer_frame(raw_df)
    if "customerID" not in norm_df.columns:
        norm_df["customerID"] = [f"CSV-{uuid.uuid4().hex[:8].upper()}" for _ in range(len(norm_df))]

    missing_cols = [c for c in REQUIRED_CANONICAL_COLUMNS if c not in norm_df.columns or norm_df[c].isna().all()]
    if missing_cols:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Missing required customer columns: {', '.join(sorted(missing_cols))}",
        )

    safe_name = filename.replace("\\", "_").replace("/", "_")
    storage_key = f"{organization_id}/batches/{uuid.uuid4().hex[:12]}_{safe_name}"
    storage_adapter.put_bytes(storage_key, raw_bytes, content_type="text/csv")

    now = datetime.now(timezone.utc)
    customer_ids: list[str] = []

    for idx, row in enumerate(norm_df.to_dict(orient="records")):
        if "Churn" in raw_df.columns:
            row["Churn"] = raw_df.iloc[idx]["Churn"]
        doc_fields = build_customer_document(row, organization_id, now)
        existing = await db["customers"].find_one(
            {
                "organizationId": organization_id,
                "externalCustomerId": doc_fields["externalCustomerId"],
            }
        )
        if existing:
            await db["customers"].update_one(
                {"_id": existing["_id"], "organizationId": organization_id},
                {"$set": doc_fields},
            )
            customer_ids.append(str(existing["_id"]))
        else:
            new_oid = ObjectId()
            doc_fields["_id"] = new_oid
            doc_fields["createdAt"] = now
            await db["customers"].insert_one(doc_fields)
            customer_ids.append(str(new_oid))

    return {
        "storage_key": storage_key,
        "storage_backend": storage_adapter.backend_name,
        "rows_ingested": len(customer_ids),
        "customer_ids": customer_ids,
    }
