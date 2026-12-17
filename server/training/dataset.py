"""Shared dataset loading and split-first helper to prevent any data leakage."""

from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from app.core.constants import TARGET_COLUMN
from app.ml.features import engineer_customer_features

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "telco_customer_churn.csv"
ARTIFACTS_DIR = Path(__file__).resolve().parents[1] / "artifacts"
DEFAULT_MODEL_PATH = ARTIFACTS_DIR / "retainiq_baseline_v1.joblib"


def load_telco_split(
    csv_path: Path = DEFAULT_DATA_PATH,
    test_size: float = 0.20,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.DataFrame]:
    """Load Telco CSV, extract binary target, and perform stratified split before fitting."""
    raw_df = pd.read_csv(csv_path)
    y = (raw_df[TARGET_COLUMN] == "Yes").astype(int)
    X_all = engineer_customer_features(raw_df)

    X_train, X_test, y_train, y_test = train_test_split(
        X_all,
        y,
        test_size=test_size,
        stratify=y,
        random_state=random_state,
    )
    return X_train, X_test, y_train, y_test, raw_df
