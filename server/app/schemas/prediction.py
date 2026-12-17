"""Pydantic v2 schemas for churn scoring, feature attribution, What-If simulation, and batch jobs."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.constants import JobStatus, RiskTier
from app.schemas.customer import CustomerFeaturesIn


class FeatureDriver(BaseModel):
    feature: str
    value: str
    impact: float = Field(..., description="Signed probability delta relative to reference baseline")
    direction: Literal["increases_risk", "reduces_risk"]


class ChurnPredictionOut(BaseModel):
    customer_id: str | None = None
    external_customer_id: str | None = None
    model_version: str
    churn_probability: float = Field(..., ge=0.0, le=1.0)
    threshold_used: float = Field(..., ge=0.0, le=1.0)
    predicted_churn: bool
    risk_tier: RiskTier
    estimated_ltv: float
    revenue_at_risk: float
    top_drivers: list[FeatureDriver] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)


class ScoreRequest(BaseModel):
    customer_id: str | None = None
    features: CustomerFeaturesIn | None = None
    persist: bool = True


class WhatIfRequest(BaseModel):
    customer_id: str
    overrides: dict[str, str | int | float] = Field(
        ...,
        description="Intervention changes (e.g. contract='One year', tech_support='Yes')",
    )


class WhatIfResponse(BaseModel):
    customer_id: str
    model_version: str
    threshold_used: float
    baseline_probability: float
    simulated_probability: float
    delta_probability: float
    baseline_risk_tier: RiskTier
    simulated_risk_tier: RiskTier
    baseline_revenue_at_risk: float
    simulated_revenue_at_risk: float
    expected_revenue_saved: float
    applied_overrides: dict[str, str | int | float]
    simulated_drivers: list[FeatureDriver] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)


class ScoringJobOut(BaseModel):
    id: str
    organization_id: str
    job_type: str
    status: JobStatus
    total_rows: int
    processed_rows: int
    progress: int = Field(..., ge=0, le=100)
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime | None = None
