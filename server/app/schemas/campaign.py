"""Pydantic v2 schemas for retention campaign tracking and ROI outcomes."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.core.constants import CampaignStatus


class CampaignCreateRequest(BaseModel):
    name: str = Field(..., min_length=3, max_length=120)
    target_segment: str = Field(..., min_length=2, max_length=100)
    offer_type: str = Field(..., min_length=3, max_length=160)
    target_customer_ids: list[str] = Field(default_factory=list)
    intervention_cost_per_user: float = Field(default=400.0, ge=0.0)
    status: CampaignStatus = CampaignStatus.ACTIVE


class CampaignUpdateRequest(BaseModel):
    status: CampaignStatus | None = None
    saved_count: int | None = Field(default=None, ge=0)
    offer_type: str | None = Field(default=None, min_length=3, max_length=160)


class CampaignOut(BaseModel):
    id: str
    organization_id: str
    name: str
    target_segment: str
    offer_type: str
    target_count: int
    target_customer_ids: list[str]
    intervention_cost_per_user: float
    status: CampaignStatus
    saved_count: int
    estimated_net_savings: float
    created_at: datetime
    updated_at: datetime | None = None
