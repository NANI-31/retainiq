"""Model artifact registry loader for FastAPI inference and health checks."""

from pathlib import Path

import joblib

from app.core.config import settings

SERVER_ROOT = Path(__file__).resolve().parents[2]
_cached_bundle: dict | None = None


def resolve_artifact_path(raw_path: str | None = None) -> Path:
    """Resolve an artifact path relative to server/."""
    target = Path(raw_path or settings.model_artifact_path)
    if not target.is_absolute():
        target = SERVER_ROOT / target
    return target


def load_model_bundle(force_reload: bool = False) -> dict | None:
    """Load the serialized Scikit-learn Joblib bundle into memory."""
    global _cached_bundle
    if _cached_bundle is not None and not force_reload:
        return _cached_bundle

    path = resolve_artifact_path()
    if not path.exists():
        return None

    _cached_bundle = joblib.load(path)
    return _cached_bundle


def get_model_bundle() -> dict | None:
    """Return the active in-memory model bundle, loading on first access."""
    return load_model_bundle(force_reload=False)
