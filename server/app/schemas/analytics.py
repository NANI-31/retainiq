"""Pydantic v2 schemas for churn overview KPIs, cohorts, segments, and threshold updates."""

from pydantic import BaseModel, Field


class OverviewKpisOut(BaseModel):
    total_customers: int
    high_critical_count: int
    predicted_churn_count: int
    predicted_churn_rate: float
    avg_churn_probability: float
    total_ltv: float
    revenue_at_risk: float
    active_campaigns: int
    active_model_version: str
    decision_threshold: float
    risk_tier_counts: dict[str, int]


class CohortCellOut(BaseModel):
    tenure_bucket: str
    contract: str
    customer_count: int
    avg_churn_prob: float
    retention_rate: float
    revenue_at_risk: float


class SegmentSummaryOut(BaseModel):
    name: str
    description: str
    customer_count: int
    avg_churn_prob: float
    total_revenue_at_risk: float
    share_pct: float


class ThresholdEconomicsConfig(BaseModel):
    fn_cost: float = Field(default=5000.0, gt=0.0)
    fp_cost: float = Field(default=350.0, ge=0.0)
    intervention_cost: float = Field(default=400.0, ge=0.0)
    save_rate: float = Field(default=0.35, gt=0.0, le=1.0)


class ThresholdActivateRequest(BaseModel):
    decision_threshold: float = Field(..., ge=0.05, le=0.95)
    fn_cost: float | None = Field(default=None, gt=0.0)
    fp_cost: float | None = Field(default=None, ge=0.0)
    intervention_cost: float | None = Field(default=None, ge=0.0)
    save_rate: float | None = Field(default=None, gt=0.0, le=1.0)
