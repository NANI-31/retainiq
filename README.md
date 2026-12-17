# RetainIQ — Explainable Customer Churn Prediction & Retention Intelligence

**RetainIQ** is a multi-tenant **Customer Churn Prediction and Retention Intelligence Platform** built with **traditional machine learning first** (leakage-free Scikit-learn pipelines, sigmoid probability calibration, cost-sensitive decision threshold optimization, counterfactual What-If simulation, cohort heatmaps, and PSI/KS drift diagnostics), paired with a **React 19 + FastAPI + MongoDB Atlas + Cloudflare R2** SaaS stack.

---

## 1. Business Problem & Engineering Thesis

Subscription and SaaS businesses lose recurring revenue when they cannot identify *which* customers are likely to churn, *why* they are at risk, or *which interventions* deliver positive ROI.

- **ML First, Not LLM Guesswork**: Churn probabilities (`[0, 1]`) are generated exclusively by cross-validated, calibrated Scikit-learn pipelines serialized with `Joblib` (`HistGradientBoostingClassifier` + `CalibratedClassifierCV`).
- **Cost-Sensitive Decisioning**: Rather than optimizing raw accuracy at `0.50`, RetainIQ sweeps probability thresholds against business unit economics (`FN cost`, `FP cost`, `intervention cost`, `save rate`) to maximize **Expected Net Retention Savings**.

---

## 2. Dataset & EDA Findings (`data/telco_customer_churn.csv`)

- **Benchmark**: IBM Telco Customer Churn (`7,043` rows, `21` columns, `1,869` churned = `26.54%` positive class).
- **Data Hygiene**: `11` rows with `tenure == 0` contain whitespace `" "` in `TotalCharges`. These are coerced to `NaN` via `pd.to_numeric(..., errors="coerce")` and imputed strictly inside training folds (`SimpleImputer(strategy="median")`).
- **Key Drivers**: Month-to-month contracts, Fiber optic plans without `TechSupport` or `OnlineSecurity`, early tenure (`0–6m`), and manual `Electronic check` billing exhibit the highest churn concentration.
- Walk-through notebook: [01_telco_eda_and_modeling.ipynb](file:///d:/Data/Github/portfolio/projects/2.retainiq/notebooks/01_telco_eda_and_modeling.ipynb).

---

## 3. Data Leakage Prevention & ML Pipeline

1. **Split First**: `train_test_split(..., stratify=y, test_size=0.20, random_state=42)` runs before any imputation, scaling, encoding, calibration, or threshold selection.
2. **Row-Independent Features** ([features.py](file:///d:/Data/Github/portfolio/projects/2.retainiq/server/app/ml/features.py)): Engineered signals (`avg_monthly_spend`, `charge_delta`, `addon_service_count`, `has_protection_bundle`, `is_month_to_month_fiber`, `is_auto_pay`, `tenure_bucket`) depend strictly on a single customer row.
3. **In-Fold `ColumnTransformer`** ([preprocessing.py](file:///d:/Data/Github/portfolio/projects/2.retainiq/server/app/ml/preprocessing.py)): `SimpleImputer` + `StandardScaler` + `OneHotEncoder(handle_unknown="ignore")` fit exclusively on `X_train` folds inside `StratifiedKFold(n_splits=5)`.
4. **OOF Threshold Selection**: The default operating threshold (`0.35`) is selected using training-set out-of-fold probabilities (`cross_val_predict`), never peeking at `X_test`.

### Calibrated Model Comparison (`1,409` Held-Out Customers)

| Algorithm | CV PR-AUC | Test ROC-AUC | Test PR-AUC | F1 (`0.50`) | F2 (`0.50`) | Brier Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`hist_gradient_boosting` *(Selected)*** | **0.6668** | **0.8456** | **0.6624** | **0.5928** | **0.5531** | **0.1351** |
| `random_forest` *(calibrated)* | 0.6649 | 0.8446 | 0.6565 | 0.5762 | 0.5350 | 0.1354 |
| `logistic_regression` *(calibrated)* | 0.6621 | 0.8452 | 0.6521 | 0.5847 | 0.5450 | 0.1364 |
| `decision_tree` *(calibrated)* | 0.6276 | 0.8404 | 0.6494 | 0.5466 | 0.4929 | 0.1377 |

- **Threshold Optimization (`0.50` → `0.35`)**: Recall increases from `52.94%` to **`72.46%`** (`271 / 374` churners caught), `F2` rises from `0.5531` to **`0.6896`**, and expected net retention savings reach **`+₹2,17,350`** on the test holdout (`fn_cost=₹5,000`, `fp_cost=₹350`, `intervention_cost=₹400`, `save_rate=0.35`).
- **Top Global Drivers (Permutation PR-AUC Drop)**: `tenure` (`0.1213`), `Contract` (`0.0549`), `is_month_to_month_fiber` (`0.0209`), `TechSupport` (`0.0160`), `TotalCharges` (`0.0159`), and `OnlineSecurity` (`0.0148`).

---

## 4. Application Architecture

```rust
2.retainiq/
├── client/                         # React 19 + Vite 8 + Tailwind v4 + Redux Toolkit + Radix UI
├── server/                         # FastAPI + Motor (MongoDB Atlas) + boto3 (R2) + Scikit-learn
│   ├── app/                        # API routes, JWT/RBAC auth, ML predictor/explainer/drift
│   ├── training/                   # train.py, evaluate.py, optimize_threshold.py, build_reference_stats.py
│   └── artifacts/                  # retainiq_baseline_v1.joblib & JSON evaluation reports
├── data/                           # IBM Telco Customer Churn CSV & schema docs
├── notebooks/                      # Executed EDA & modeling walkthrough notebook
└── docs/                           # architecture.md, ml-pipeline-and-leakage.md, threshold-economics.md
```

Detailed engineering notes:
- [System Architecture](file:///d:/Data/Github/portfolio/projects/2.retainiq/docs/architecture.md)
- [ML Pipeline & Data Leakage Prevention](file:///d:/Data/Github/portfolio/projects/2.retainiq/docs/ml-pipeline-and-leakage.md)
- [Cost-Sensitive Threshold Economics & Drift](file:///d:/Data/Github/portfolio/projects/2.retainiq/docs/threshold-economics.md)

---

## 5. Local Development & Verification

### Start Backend (`server/`)

```rust
cd server
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### Start Frontend (`client/`)

```rust
cd client
pnpm run dev
```

### Run Offline ML Training & Verification

```rust
# Server syntax & FastAPI import check (inside server/)
.\.venv\Scripts\python.exe -m compileall app training
.\.venv\Scripts\python.exe -c "from app.main import app; print('FastAPI routes:', len(app.routes))"

# Re-train, evaluate & export artifacts (inside server/)
.\.venv\Scripts\python.exe -m training.train
.\.venv\Scripts\python.exe -m training.evaluate
.\.venv\Scripts\python.exe -m training.optimize_threshold
.\.venv\Scripts\python.exe -m training.build_reference_stats

# Lint & build frontend (inside client/)
pnpm run lint
pnpm run build
```

---

## 6. Deployment Guide (Docker-Free Vercel + Render)

1. **Frontend (`client/` on Vercel)**: Set Root Directory to `client`, configure `VITE_API_URL=https://<render-service>.onrender.com/api/v1`, and deploy (`vercel.json` handles SPA rewrites).
2. **Backend (`server/` on Render)**: Set Root Directory to `server`, Build Command `pip install -r requirements.txt`, Start Command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, and configure `MONGODB_URI`, `CORS_ORIGIN`, `JWT_ACCESS_SECRET`, `JWT_REFRESH_SECRET`, and optional Cloudflare R2 credentials.
