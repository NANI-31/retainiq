"""Canonical domain constants, feature schemas, and risk-tier helpers for RetainIQ."""

from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"
    ANALYST = "analyst"
    MEMBER = "member"


class RiskTier(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class CampaignStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"


ID_COLUMN = "customerID"
TARGET_COLUMN = "Churn"

ADDON_SERVICE_COLUMNS = [
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]

RAW_NUMERIC_COLUMNS = [
    "SeniorCitizen",
    "tenure",
    "MonthlyCharges",
    "TotalCharges",
]

RAW_CATEGORICAL_COLUMNS = [
    "gender",
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
]

ENGINEERED_NUMERIC_COLUMNS = [
    "avg_monthly_spend",
    "charge_delta",
    "addon_service_count",
    "has_protection_bundle",
    "is_month_to_month_fiber",
    "is_auto_pay",
]

ENGINEERED_CATEGORICAL_COLUMNS = [
    "tenure_bucket",
]

NUMERIC_FEATURE_COLUMNS = RAW_NUMERIC_COLUMNS + ENGINEERED_NUMERIC_COLUMNS
CATEGORICAL_FEATURE_COLUMNS = RAW_CATEGORICAL_COLUMNS + ENGINEERED_CATEGORICAL_COLUMNS
MODEL_FEATURE_COLUMNS = NUMERIC_FEATURE_COLUMNS + CATEGORICAL_FEATURE_COLUMNS

SNAKE_TO_TELCO_MAP = {
    "external_customer_id": "customerID",
    "gender": "gender",
    "senior_citizen": "SeniorCitizen",
    "partner": "Partner",
    "dependents": "Dependents",
    "tenure_months": "tenure",
    "phone_service": "PhoneService",
    "multiple_lines": "MultipleLines",
    "internet_service": "InternetService",
    "online_security": "OnlineSecurity",
    "online_backup": "OnlineBackup",
    "device_protection": "DeviceProtection",
    "tech_support": "TechSupport",
    "streaming_tv": "StreamingTV",
    "streaming_movies": "StreamingMovies",
    "contract": "Contract",
    "paperless_billing": "PaperlessBilling",
    "payment_method": "PaymentMethod",
    "monthly_charges": "MonthlyCharges",
    "total_charges": "TotalCharges",
}

DEFAULT_COST_CONFIG = {
    "fn_cost": 5000.0,
    "fp_cost": 350.0,
    "intervention_cost": 400.0,
    "save_rate": 0.35,
}


def assign_risk_tier(probability: float, threshold: float = 0.40) -> RiskTier:
    """Map calibrated churn probability to a business risk tier relative to the active threshold."""
    high_cutoff = max(threshold, 0.35)
    critical_cutoff = max(high_cutoff + 0.25, 0.70)
    medium_cutoff = max(high_cutoff * 0.55, 0.18)

    if probability >= critical_cutoff:
        return RiskTier.CRITICAL
    if probability >= high_cutoff:
        return RiskTier.HIGH
    if probability >= medium_cutoff:
        return RiskTier.MEDIUM
    return RiskTier.LOW
