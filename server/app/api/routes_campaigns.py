"""Tenant-scoped retention campaign management and ROI tracking routes."""

from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, status

from app.api.deps import find_tenant_record_or_404, get_current_user, get_database, require_roles
from app.core.constants import DEFAULT_COST_CONFIG, Role
from app.schemas.campaign import CampaignCreateRequest, CampaignOut, CampaignUpdateRequest
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


def _serialize_campaign(doc: dict) -> CampaignOut:
    targets = doc.get("targetCustomerIds") or []
    return CampaignOut(
        id=str(doc["_id"]),
        organization_id=doc["organizationId"],
        name=doc["name"],
        target_segment=doc["targetSegment"],
        offer_type=doc["offerType"],
        target_count=len(targets),
        target_customer_ids=targets,
        intervention_cost_per_user=float(doc.get("interventionCostPerUser", 400.0)),
        status=doc["status"],
        saved_count=int(doc.get("savedCount", 0)),
        estimated_net_savings=float(doc.get("estimatedNetSavings", 0.0)),
        created_at=doc["createdAt"],
        updated_at=doc.get("updatedAt"),
    )


def _compute_campaign_savings(
    target_count: int,
    saved_count: int,
    cost_per_user: float,
    fn_cost: float = DEFAULT_COST_CONFIG["fn_cost"],
    save_rate: float = DEFAULT_COST_CONFIG["save_rate"],
) -> float:
    total_spend = target_count * cost_per_user
    gross_value = (saved_count * fn_cost) if saved_count > 0 else (target_count * save_rate * fn_cost)
    return round(float(gross_value - total_spend), 2)


@router.get("", response_model=list[CampaignOut])
async def list_campaigns(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """List retention campaigns scoped strictly to the caller's organization."""
    docs = (
        await db["retentionCampaigns"]
        .find({"organizationId": current_user["organizationId"]})
        .sort("createdAt", -1)
        .to_list(length=100)
    )
    return [_serialize_campaign(d) for d in docs]


@router.post("", response_model=CampaignOut, status_code=status.HTTP_201_CREATED)
async def create_campaign(
    payload: CampaignCreateRequest,
    current_user: dict = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
    db=Depends(get_database),
):
    """Launch a retention campaign targeting high-risk customers."""
    org_id = current_user["organizationId"]
    target_ids = list(payload.target_customer_ids)
    if not target_ids:
        high_risk = (
            await db["customers"]
            .find({"organizationId": org_id, "latestRiskTier": {"$in": ["critical", "high"]}})
            .sort("latestChurnProb", -1)
            .to_list(length=25)
        )
        target_ids = [str(d["_id"]) for d in high_risk]

    org_doc = await db["organizations"].find_one({"_id": ObjectId(org_id)})
    cost_cfg = (org_doc or {}).get("costConfig") or DEFAULT_COST_CONFIG
    est_savings = _compute_campaign_savings(
        target_count=len(target_ids),
        saved_count=0,
        cost_per_user=payload.intervention_cost_per_user,
        fn_cost=float(cost_cfg.get("fn_cost", 5000.0)),
        save_rate=float(cost_cfg.get("save_rate", 0.35)),
    )

    now = datetime.now(timezone.utc)
    camp_oid = ObjectId()
    doc = {
        "_id": camp_oid,
        "organizationId": org_id,
        "name": payload.name.strip(),
        "targetSegment": payload.target_segment.strip(),
        "offerType": payload.offer_type.strip(),
        "targetCustomerIds": target_ids,
        "interventionCostPerUser": payload.intervention_cost_per_user,
        "status": payload.status.value,
        "savedCount": 0,
        "estimatedNetSavings": est_savings,
        "createdAt": now,
        "updatedAt": now,
    }
    await db["retentionCampaigns"].insert_one(doc)

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        action="campaign.create",
        resource_type="retentionCampaign",
        resource_id=str(camp_oid),
        metadata={"name": doc["name"], "target_count": len(target_ids)},
    )
    return _serialize_campaign(doc)


@router.patch("/{campaign_id}", response_model=CampaignOut)
async def update_campaign(
    campaign_id: str,
    payload: CampaignUpdateRequest,
    current_user: dict = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
    db=Depends(get_database),
):
    """Update a retention campaign's status, offer, or saved customer count."""
    org_id = current_user["organizationId"]
    doc = await find_tenant_record_or_404(
        db, "retentionCampaigns", campaign_id, org_id, label="retention campaign"
    )

    updates: dict = {"updatedAt": datetime.now(timezone.utc)}
    if payload.status is not None:
        updates["status"] = payload.status.value
    if payload.offer_type is not None:
        updates["offerType"] = payload.offer_type.strip()
    if payload.saved_count is not None:
        updates["savedCount"] = payload.saved_count
        org_doc = await db["organizations"].find_one({"_id": ObjectId(org_id)})
        cost_cfg = (org_doc or {}).get("costConfig") or DEFAULT_COST_CONFIG
        updates["estimatedNetSavings"] = _compute_campaign_savings(
            target_count=len(doc.get("targetCustomerIds") or []),
            saved_count=payload.saved_count,
            cost_per_user=float(doc.get("interventionCostPerUser", 400.0)),
            fn_cost=float(cost_cfg.get("fn_cost", 5000.0)),
            save_rate=float(cost_cfg.get("save_rate", 0.35)),
        )

    await db["retentionCampaigns"].update_one(
        {"_id": doc["_id"], "organizationId": org_id},
        {"$set": updates},
    )
    doc.update(updates)
    return _serialize_campaign(doc)
