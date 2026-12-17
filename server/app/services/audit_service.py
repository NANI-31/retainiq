"""Tenant-scoped audit logging service."""

from datetime import datetime, timezone


async def record_audit_log(
    db,
    *,
    organization_id: str,
    actor_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    metadata: dict | None = None,
) -> None:
    """Write an immutable audit event to MongoDB."""
    await db["auditLogs"].insert_one(
        {
            "organizationId": organization_id,
            "actorId": actor_id,
            "action": action,
            "resourceType": resource_type,
            "resourceId": resource_id,
            "metadata": metadata or {},
            "timestamp": datetime.now(timezone.utc),
        }
    )
