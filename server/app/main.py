"""Unified FastAPI application entry point for RetainIQ."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_analytics import router as analytics_router
from app.api.routes_auth import router as auth_router
from app.api.routes_campaigns import router as campaigns_router
from app.api.routes_customers import router as customers_router
from app.api.routes_health import router as health_router
from app.api.routes_models import router as models_router
from app.api.routes_predictions import router as predictions_router
from app.core.config import settings
from app.core.db import close_mongo_connection, connect_to_mongo
from app.ml.registry import load_model_bundle

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Preload ML model artifacts and open MongoDB Atlas connection on startup."""
    bundle = load_model_bundle()
    if bundle:
        logger.info("Loaded model %s (%s)", bundle.get("model_version"), bundle.get("algorithm"))
    else:
        logger.warning("No model artifact found at %s", settings.model_artifact_path)

    try:
        await connect_to_mongo()
    except Exception as exc:
        logger.warning("MongoDB startup connection warning: %s", exc)

    yield
    await close_mongo_connection()


app = FastAPI(
    title="RetainIQ API",
    version="0.2.0",
    description="Unified FastAPI backend and ML churn intelligence service.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(customers_router, prefix="/api/v1")
app.include_router(predictions_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(models_router, prefix="/api/v1")
app.include_router(campaigns_router, prefix="/api/v1")
