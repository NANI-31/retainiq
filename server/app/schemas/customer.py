"""Pydantic v2 schemas for customer profiles, CSV ingestion, and customer events."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.constants import RiskTier


class CustomerFeaturesIn(BaseModel):
    external_customer_id: str = Field(..., min_length=1, max_length=80)
    gender: Literal["Male", "Female"]
    senior_citizen: int = Field(..., ge=0, le=1)
    partner: Literal["Yes", "No"]
    dependents: Literal["Yes", "No"]
    tenure_months: int = Field(..., ge=0, le=120)
    phone_service: Literal["Yes", "No"]
    multiple_lines: Literal["Yes", "No", "No phone service"]
    internet_service: Literal["DSL", "Fiber optic", "No"]
    online_security: Literal["Yes", "No", "No internet service"]
    online_backup: Literal["Yes", "No", "No internet service"]
    device_protection: Literal["Yes", "No", "No internet service"]
    tech_support: Literal["Yes", "No", "No internet service"]
    streaming_tv: Literal["Yes", "No", "No internet service"]
    streaming_movies: Literal["Yes", "No", "No internet service"]
    contract: Literal["Month-to-month", "One year", "Two year"]
    paperless_billing: Literal["Yes", "No"]
    payment_method: str = Field(..., min_length=2, max_length=80)
    monthly_charges: float = Field(..., ge=0.0)
    total_charges: float | None = Field(default=None, ge=0.0)


class CustomerServicesOut(BaseModel):
    phone_service: str
    multiple_lines: str
    internet_service: str
    online_security: str
    online_backup: str
    device_protection: str
    tech_support: str
    streaming_tv: str
    streaming_movies: str


class CustomerOut(BaseModel):
    id: str
    organization_id: str
    external_customer_id: str
    gender: str
    senior_citizen: int
    partner: str
    dependents: str
    tenure_months: int
    contract: str
    paperless_billing: str
    payment_method: str
    monthly_charges: float
    total_charges: float | None = None
    services: CustomerServicesOut
    estimated_ltv: float
    latest_churn_prob: float | None = None
    latest_risk_tier: RiskTier | None = None
    actual_churned: bool | None = None
    created_at: datetime


class CustomerListOut(BaseModel):
    items: list[CustomerOut]
    total: int
    page: int
    page_size: int


class CsvUploadResponse(BaseModel):
    job_id: str
    storage_key: str
    storage_backend: str
    rows_ingested: int
    status: str
