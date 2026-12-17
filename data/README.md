# RetainIQ — Datasets

## Primary Benchmark Dataset: IBM Telco Customer Churn

- **File**: `data/telco_customer_churn.csv`
- **Rows**: `7,043` customers (`~26.5%` positive `Churn == "Yes"`)
- **Columns**: `21` (`customerID`, demographics, account tenure & contract, subscribed services, billing charges in **INR `₹`**, `Churn` target)

### Known Data Quality & Leakage Notes

1. **`TotalCharges` Whitespace Strings**: `11` rows with `tenure == 0` have `" "` instead of numeric values. Always coerce via `pd.to_numeric(df["TotalCharges"], errors="coerce")` and impute inside the training-fold `ColumnTransformer` (`SimpleImputer(strategy="median")`) *after* `train_test_split`.
2. **Identifier Removal**: Drop `customerID` before modeling so models cannot memorize IDs.
3. **Imbalanced Target**: Accuracy alone is misleading (~73.5% majority baseline). Optimize and evaluate using `PR-AUC`, `ROC-AUC`, `F2` (`beta=2`), `Recall`, `Precision`, `Brier Score`, and **Expected Net Retention Savings**.
