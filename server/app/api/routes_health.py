"""Health and cold-start wake-up endpoint."""

from fastapi import APIRouter

from app.core.db import connect_to_mongo, get_db_instance
from app.core.storage import storage_adapter
from app.ml.registry import get_model_bundle

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """Verify MongoDB Atlas connectivity and loaded ML model readiness."""
    db = get_db_instance()
    if db is None:
        try:
            db = await connect_to_mongo()
        except Exception:
            db = None

    db_ok = False
    if db is not None:
        try:
            await db.command("ping")
            db_ok = True
        except Exception:
            db_ok = False

    bundle = get_model_bundle()
    return {
        "status": "ok" if (db_ok and bundle is not None) else "degraded",
        "database": "connected" if db_ok else "unavailable",
        "storage": storage_adapter.backend_name,
        "model_loaded": bundle is not None,
        "model_version": bundle.get("model_version") if bundle else None,
        "algorithm": bundle.get("algorithm") if bundle else None,
    }
