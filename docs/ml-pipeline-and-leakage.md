# RetainIQ — ML Pipeline & Data Leakage Prevention

## 1. Split-First Hygiene

Every modeling step obeys strict train/test separation inside `server/training/dataset.py` and `server/training/train.py`:

```rust
Raw Telco CSV (7,043 rows)
        │
        ▼  1. Stateless Row-Wise Engineering (features.py — zero cross-row stats)
Engineered Feature Frame
        │
        ▼  2. Stratified Train/Test Split FIRST (80% = 5,634 train | 20% = 1,409 test)
        ├──► Train Split (5,634) ──► 5-Fold StratifiedKFold + GridSearchCV
        │                               └── ColumnTransformer fit INSIDE each fold
        │                               └── CalibratedClassifierCV (sigmoid, cv=5)
        │                               └── OOF Probabilities -> Cost-Optimal Threshold (0.35)
        └──► Test Split (1,409)  ──► Held-Out Evaluation ONLY (ROC-AUC, PR-AUC, Brier, Economics)
```

### Why `TotalCharges` Requires Special Care

- `11` rows with `tenure == 0` store `" "` (whitespace) in `TotalCharges`.
- `normalize_customer_frame` coerces them via `pd.to_numeric(..., errors="coerce")` to `NaN` *without* computing any cross-row median.
- `SimpleImputer(strategy="median")` inside `ColumnTransformer` computes the median strictly on training folds (`training/dataset.py` + `training/train.py`).

## 2. Deterministic Feature Engineering (`app/ml/features.py`)

| Engineered Feature | Formula / Rule | Rationale |
| :--- | :--- | :--- |
| `avg_monthly_spend` | `TotalCharges / tenure` when `tenure > 0`, else `MonthlyCharges` | Smooths lifetime monthly spend |
| `charge_delta` | `MonthlyCharges - avg_monthly_spend` | Captures recent bill increases / price shock |
| `addon_service_count` | Count of `"Yes"` across 6 add-ons | Measures product stickiness |
| `has_protection_bundle` | `1` if `OnlineSecurity == "Yes"` or `TechSupport == "Yes"` | Strongest protective service signal |
| `is_month_to_month_fiber` | `1` if `Month-to-month` AND `Fiber optic` | Captures highest-churn interaction segment |
| `is_auto_pay` | `1` if `"automatic"` in `PaymentMethod` | Distinguishes sticky autopay vs manual electronic check |
| `tenure_bucket` | `0-6m`, `7-12m`, `13-24m`, `25-48m`, `49m+` | Aligns model features with cohort retention curves |

## 3. Probability Calibration & Benchmark Results

Because class imbalance weighting (`class_weight="balanced"`) distorts raw probabilities upward, each candidate model is wrapped with `CalibratedClassifierCV(method="sigmoid", cv=5)`.

| Algorithm | CV PR-AUC | Test ROC-AUC | Test PR-AUC | F1 (`0.50`) | F2 (`0.50`) | Brier Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`hist_gradient_boosting` *(Selected)*** | **0.6668** | **0.8456** | **0.6624** | **0.5928** | **0.5531** | **0.1351** |
| `random_forest` *(calibrated)* | 0.6649 | 0.8446 | 0.6565 | 0.5762 | 0.5350 | 0.1354 |
| `logistic_regression` *(calibrated)* | 0.6621 | 0.8452 | 0.6521 | 0.5847 | 0.5450 | 0.1364 |
| `decision_tree` *(calibrated)* | 0.6276 | 0.8404 | 0.6494 | 0.5466 | 0.4929 | 0.1377 |
