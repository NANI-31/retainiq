# RetainIQ — System Architecture

## 1. Two-Folder Hybrid Deployment Topology

RetainIQ separates the **React 19 Analytics Dashboard** (`client/`) from the **Unified Python FastAPI & Scikit-learn Service** (`server/`) so both apps deploy cleanly without Docker or monorepo overhead:

```rust
React 19 + Vite 8 + Tailwind v4 (client/ — Vercel)
        │   VITE_API_URL + CORS + Bearer PyJWT
        ▼  REST (/api/v1/*)
Unified Python FastAPI Backend & ML Service (server/ — Render)
   ├── Auth & RBAC Layer (PyJWT Access/Refresh · bcrypt · admin/analyst/member · organizationId Guard)
   ├── Persistence & Object Storage
   │     ├──► MongoDB Atlas (users, organizations, customers, customerEvents, predictions,
   │     │                   customerSegments, retentionCampaigns, modelVersions,
   │     │                   modelEvaluations, scoringJobs, auditLogs)
   │     └──► Cloudflare R2 / Local Disk (CSV batch archives, Joblib model bundles)
   └── ML Inference & Analytics Engine
         ├── Preprocessing & Feature Hygiene (features.py · preprocessing.py)
         ├── Calibrated Inference & Risk Tiering (predictor.py · registry.py)
         ├── Per-Customer Perturbation Explainer & What-If Simulator (explainer.py)
         ├── Cost-Sensitive Threshold Economics (routes_models.py)
         └── PSI / KS Feature & Prediction Drift Diagnostics (drift.py)
```

## 2. Multi-Tenant Data Isolation

1. **JWT Tenant Claims**: Every access token embeds `sub` (`userId`), `org_id` (`organizationId`), and `role`.
2. **Dependency Enforcement**: `get_current_user` and `find_tenant_record_or_404` in `server/app/api/deps.py` require `organizationId` on every database query. Cross-tenant requests return `404 Not Found` rather than leaking record existence.
3. **RBAC Guards**: `require_roles(Role.ADMIN, Role.ANALYST)` protects CSV batch ingestion, batch re-scoring, threshold activation, and campaign creation/updates; `Role.ADMIN` exclusively manages org member creation and role changes.

## 3. Asynchronous Batch Scoring

Uploaded CSV batches (`POST /api/v1/customers/upload-csv`) are validated, archived to Cloudflare R2 (or local storage fallback), upserted into `customers`, and scored in 250-row chunks via FastAPI `BackgroundTasks`. Progress (`0–100%`) is tracked inside `scoringJobs` and polled by the React client (`useJobPolling.js`).
