"""Stateless, leakage-free feature engineering shared across training and inference."""

import numpy as np
import pandas as pd

from app.core.constants import (
    ADDON_SERVICE_COLUMNS,
    MODEL_FEATURE_COLUMNS,
    RAW_CATEGORICAL_COLUMNS,
    RAW_NUMERIC_COLUMNS,
    SNAKE_TO_TELCO_MAP,
)


def _tenure_bucket(tenure: float) -> str:
    if tenure <= 6:
        return "0-6m"
    if tenure <= 12:
        return "7-12m"
    if tenure <= 24:
        return "13-24m"
    if tenure <= 48:
        return "25-48m"
    return "49m+"


def normalize_customer_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize snake_case API keys or Telco CSV columns into canonical feature names."""
    normalized = df.copy()
    rename_map = {src: dst for src, dst in SNAKE_TO_TELCO_MAP.items() if src in normalized.columns and dst not in normalized.columns}
    if rename_map:
        normalized = normalized.rename(columns=rename_map)

    for col in RAW_NUMERIC_COLUMNS:
        if col not in normalized.columns:
            normalized[col] = np.nan
        normalized[col] = pd.to_numeric(normalized[col], errors="coerce")

    for col in RAW_CATEGORICAL_COLUMNS:
        if col not in normalized.columns:
            normalized[col] = np.nan
        else:
            normalized[col] = normalized[col].where(normalized[col].notna(), np.nan)

    return normalized


def engineer_customer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute strictly per-row deterministic churn features without cross-row statistics."""
    out = normalize_customer_frame(df)

    tenure = out["tenure"].fillna(0.0).clip(lower=0.0)
    monthly = out["MonthlyCharges"].fillna(0.0)
    total = out["TotalCharges"]

    valid_avg = (tenure > 0) & total.notna()
    avg_spend = np.where(valid_avg, total / np.maximum(tenure, 1.0), monthly)
    out["avg_monthly_spend"] = avg_spend
    out["charge_delta"] = monthly - avg_spend

    addon_yes = pd.DataFrame(
        {col: (out[col].astype(str) == "Yes").astype(int) for col in ADDON_SERVICE_COLUMNS},
        index=out.index,
    )
    out["addon_service_count"] = addon_yes.sum(axis=1)
    out["has_protection_bundle"] = (
        (out["OnlineSecurity"].astype(str) == "Yes") | (out["TechSupport"].astype(str) == "Yes")
    ).astype(int)
    out["is_month_to_month_fiber"] = (
        (out["Contract"].astype(str) == "Month-to-month") & (out["InternetService"].astype(str) == "Fiber optic")
    ).astype(int)
    out["is_auto_pay"] = out["PaymentMethod"].fillna("").astype(str).str.lower().str.contains("automatic").astype(int)
    out["tenure_bucket"] = tenure.map(_tenure_bucket)

    return out[MODEL_FEATURE_COLUMNS].copy()
