# RetainIQ — Cost-Sensitive Threshold Economics & Drift Monitoring

## 1. Why Accuracy & `0.50` Thresholds Fail on Churn

On the IBM Telco benchmark (`26.54%` churn rate), predicting `"No"` for every customer yields `73.46%` accuracy while missing 100% of churners. Even a strong classifier at `threshold = 0.50` misses nearly half of true churners (`52.94%` recall on the test holdout).

## 2. Expected Net Retention Savings Formula

For any probability threshold `t` in `[0.10, 0.90]`, RetainIQ evaluates:

```rust
gross_saved          = TP(t) * save_rate * fn_cost
intervention_spend   = (TP(t) + FP(t)) * intervention_cost
fp_waste             = FP(t) * fp_cost
expected_net_savings = gross_saved - intervention_spend - fp_waste
```

Default unit economics (`DEFAULT_COST_CONFIG`):
- `fn_cost = ₹5,000` (customer value lost when a true churner is missed)
- `fp_cost = ₹350` (wasted outreach / discount friction on a loyal customer)
- `intervention_cost = ₹400` (retention offer + Customer Success cost per targeted account)
- `save_rate = 0.35` (expected fraction of targeted true churners retained)

### Observed Held-Out Comparison (`1,409` Test Customers)

| Metric | Default (`0.50`) | Cost-Optimal (`0.35`) | Impact |
| :--- | :---: | :---: | :--- |
| **Recall (Churners Caught)** | `52.94%` (`198 / 374`) | **`72.46%` (`271 / 374`)** | `+73` additional churners caught |
| **Precision** | `67.35%` | `57.78%` | Controlled false-positive outreach |
| **F1 Score** | `0.5928` | **`0.6429`** | `+0.0501` |
| **F2 Score (Recall-Weighted)** | `0.5531` | **`0.6896`** | `+0.1365` |
| **Expected Net Savings** | — | **`+₹2,17,350`** | `₹4,74,250` saved − `₹1,87,600` spend − `₹69,300` FP waste |

## 3. Production Drift Monitoring (`app/ml/drift.py`)

Training-fold distributions (`5,634` rows) are exported to `server/artifacts/reference_stats.json`. At runtime, `GET /api/v1/analytics/drift` computes:
- **Population Stability Index (PSI)** across `tenure`, `MonthlyCharges`, `TotalCharges`, `avg_monthly_spend`, `Contract`, `InternetService`, `PaymentMethod`, and predicted churn probabilities (`< 0.10` stable, `0.10–0.25` moderate shift, `>= 0.25` significant drift).
- **Two-Sample Kolmogorov–Smirnov (KS) Statistic** on predicted churn probability scores.
