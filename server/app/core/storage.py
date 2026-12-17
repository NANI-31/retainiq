"""Object storage adapter supporting Cloudflare R2 (boto3) with local disk fallback."""

from pathlib import Path

import boto3
from botocore.config import Config as BotoConfig

from app.core.config import settings

LOCAL_STORAGE_ROOT = Path(__file__).resolve().parents[2] / "storage" / "uploads"


class StorageAdapter:
    """Persist CSV batch uploads and model artifacts in R2 or local dev storage."""

    def __init__(self) -> None:
        self._client = None
        if settings.r2_configured:
            self._client = boto3.client(
                "s3",
                endpoint_url=settings.r2_endpoint,
                aws_access_key_id=settings.r2_access_key_id,
                aws_secret_access_key=settings.r2_secret_access_key,
                region_name="auto",
                config=BotoConfig(signature_version="s3v4"),
            )

    @property
    def backend_name(self) -> str:
        return "cloudflare_r2" if self._client is not None else "local_disk"

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        """Store raw bytes under the given storage key."""
        if self._client is not None:
            self._client.put_object(
                Bucket=settings.r2_bucket,
                Key=key,
                Body=data,
                ContentType=content_type,
            )
            return key

        dest = LOCAL_STORAGE_ROOT / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return key

    def get_bytes(self, key: str) -> bytes:
        """Retrieve raw bytes from R2 or local storage."""
        if self._client is not None:
            resp = self._client.get_object(Bucket=settings.r2_bucket, Key=key)
            return resp["Body"].read()

        src = LOCAL_STORAGE_ROOT / key
        return src.read_bytes()


storage_adapter = StorageAdapter()
