"""Async MongoDB Atlas connection lifecycle and collection index initialization."""

import certifi
from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings

client = None
db = None


async def connect_to_mongo():
    """Open the MongoDB Atlas client and ensure required collection indexes."""
    global client, db
    uri = settings.db_uri
    if not uri:
        return None

    if client is None:
        if uri.startswith("mongodb+srv://") or "tls=true" in uri.lower():
            new_client = AsyncIOMotorClient(
                uri,
                serverSelectionTimeoutMS=10000,
                tlsCAFile=certifi.where(),
            )
        else:
            new_client = AsyncIOMotorClient(uri, serverSelectionTimeoutMS=10000)

        try:
            new_db = new_client[settings.mongodb_db_name]
            await new_client.admin.command("ping")
            await ensure_indexes(new_db)
            client = new_client
            db = new_db
        except Exception:
            new_client.close()
            raise

    return db


async def close_mongo_connection():
    """Close the active MongoDB client cleanly on application shutdown."""
    global client, db
    if client is not None:
        client.close()
    client = None
    db = None


def get_db_instance():
    """Return the active MongoDB database object, if connected."""
    return db


async def ensure_indexes(database):
    """Create all unique and tenant-scoped compound indexes across collections."""
    await database["users"].create_index([("email", 1)], unique=True)
    await database["users"].create_index([("organizationId", 1), ("role", 1)])

    await database["organizations"].create_index([("slug", 1)], unique=True)

    await database["customers"].create_index(
        [("organizationId", 1), ("externalCustomerId", 1)], unique=True
    )
    await database["customers"].create_index(
        [("organizationId", 1), ("contract", 1), ("tenureMonths", 1)]
    )

    await database["customerEvents"].create_index(
        [("organizationId", 1), ("customerId", 1), ("occurredAt", -1)]
    )

    await database["predictions"].create_index(
        [("organizationId", 1), ("customerId", 1), ("scoredAt", -1)]
    )
    await database["predictions"].create_index(
        [("organizationId", 1), ("riskTier", 1)]
    )

    await database["customerSegments"].create_index(
        [("organizationId", 1), ("name", 1)], unique=True
    )

    await database["retentionCampaigns"].create_index(
        [("organizationId", 1), ("status", 1), ("createdAt", -1)]
    )

    await database["modelVersions"].create_index([("versionTag", 1)], unique=True)
    await database["modelVersions"].create_index([("isActive", 1)])

    await database["modelEvaluations"].create_index([("modelVersion", 1)])

    await database["scoringJobs"].create_index([("organizationId", 1), ("createdAt", -1)])

    await database["auditLogs"].create_index([("organizationId", 1), ("timestamp", -1)])
