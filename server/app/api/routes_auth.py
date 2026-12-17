"""Multi-tenant authentication, JWT refresh rotation, and RBAC member management routes."""

from datetime import datetime, timezone
import re
import secrets

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import find_tenant_record_or_404, get_current_user, get_database, require_roles
from app.core.constants import DEFAULT_COST_CONFIG, Role
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.schemas.auth import (
    AuthSessionOut,
    CreateMemberRequest,
    LoginRequest,
    OrganizationOut,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
    UpdateMemberRoleRequest,
    UserOut,
)
from app.services.audit_service import record_audit_log
from app.services.seed_service import seed_demo_workspace

router = APIRouter(prefix="/auth", tags=["auth"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-") or "workspace"
    return f"{base}-{secrets.token_hex(3)}"


def _serialize_user(user_doc: dict) -> UserOut:
    return UserOut(
        id=str(user_doc["_id"]),
        name=user_doc["name"],
        email=user_doc["email"],
        role=Role(user_doc["role"]),
        organization_id=user_doc["organizationId"],
    )


def _serialize_org(org_doc: dict) -> OrganizationOut:
    return OrganizationOut(
        id=str(org_doc["_id"]),
        name=org_doc["name"],
        slug=org_doc["slug"],
        active_model_version=org_doc.get("activeModelVersion", "retainiq_baseline_v1"),
        decision_threshold=float(org_doc.get("decisionThreshold", 0.35)),
    )


async def _issue_session(db, user_doc: dict, org_doc: dict) -> AuthSessionOut:
    user_id = str(user_doc["_id"])
    org_id = user_doc["organizationId"]

    access_token = create_access_token(
        user_id=user_id,
        organization_id=org_id,
        role=user_doc["role"],
        email=user_doc["email"],
    )
    refresh_token = create_refresh_token(user_id=user_id, organization_id=org_id)

    await db["users"].update_one(
        {"_id": user_doc["_id"], "organizationId": org_id},
        {"$set": {"refreshTokenHash": hash_token(refresh_token), "updatedAt": datetime.now(timezone.utc)}},
    )

    return AuthSessionOut(
        user=_serialize_user(user_doc),
        organization=_serialize_org(org_doc),
        tokens=TokenPair(access_token=access_token, refresh_token=refresh_token),
    )


@router.post("/register", response_model=AuthSessionOut, status_code=status.HTTP_201_CREATED)
async def register_organization(payload: RegisterRequest, db=Depends(get_database)):
    """Register a new organization, create its admin user, and optionally seed demo data."""
    existing = await db["users"].find_one({"email": payload.email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    now = datetime.now(timezone.utc)
    org_oid = ObjectId()
    org_id = str(org_oid)
    org_doc = {
        "_id": org_oid,
        "name": payload.organization_name.strip(),
        "slug": _slugify(payload.organization_name),
        "costConfig": DEFAULT_COST_CONFIG,
        "activeModelVersion": "retainiq_baseline_v1",
        "decisionThreshold": 0.35,
        "createdAt": now,
    }
    await db["organizations"].insert_one(org_doc)

    user_oid = ObjectId()
    user_doc = {
        "_id": user_oid,
        "name": payload.name.strip(),
        "email": payload.email,
        "passwordHash": hash_password(payload.password),
        "role": Role.ADMIN.value,
        "organizationId": org_id,
        "isActive": True,
        "refreshTokenHash": None,
        "createdAt": now,
        "updatedAt": now,
    }
    await db["users"].insert_one(user_doc)

    seeded_count = 0
    if payload.seed_demo:
        seeded_count = await seed_demo_workspace(db, organization_id=org_id, limit=150)

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=str(user_oid),
        action="auth.register",
        resource_type="organization",
        resource_id=org_id,
        metadata={"email": payload.email, "seeded_customers": seeded_count},
    )

    return await _issue_session(db, user_doc, org_doc)


@router.post("/login", response_model=AuthSessionOut)
async def login(payload: LoginRequest, db=Depends(get_database)):
    """Authenticate email/password and issue a fresh JWT session."""
    user_doc = await db["users"].find_one({"email": payload.email})
    if not user_doc or not verify_password(payload.password, user_doc["passwordHash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user_doc.get("isActive", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )

    org_doc = await db["organizations"].find_one({"_id": ObjectId(user_doc["organizationId"])})
    if not org_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )

    return await _issue_session(db, user_doc, org_doc)


@router.post("/refresh", response_model=AuthSessionOut)
async def refresh_session(payload: RefreshRequest, db=Depends(get_database)):
    """Validate and rotate an active refresh token."""
    decoded = decode_token(payload.refresh_token, token_type="refresh")
    user_id = decoded.get("sub", "")
    org_id = decoded.get("org_id", "")

    if not ObjectId.is_valid(user_id) or not org_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token subject.",
        )

    user_doc = await db["users"].find_one({"_id": ObjectId(user_id), "organizationId": org_id})
    if not user_doc or not user_doc.get("isActive", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive.",
        )

    if user_doc.get("refreshTokenHash") != hash_token(payload.refresh_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked or rotated.",
        )

    org_doc = await db["organizations"].find_one({"_id": ObjectId(org_id)})
    if not org_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )

    return await _issue_session(db, user_doc, org_doc)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(current_user: dict = Depends(get_current_user), db=Depends(get_database)):
    """Revoke the user's stored refresh token hash."""
    await db["users"].update_one(
        {"_id": ObjectId(current_user["id"]), "organizationId": current_user["organizationId"]},
        {"$set": {"refreshTokenHash": None, "updatedAt": datetime.now(timezone.utc)}},
    )


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user), db=Depends(get_database)):
    """Return the authenticated user and organization metadata."""
    org_doc = await db["organizations"].find_one({"_id": ObjectId(current_user["organizationId"])})
    if not org_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

    return {
        "user": UserOut(
            id=current_user["id"],
            name=current_user["name"],
            email=current_user["email"],
            role=Role(current_user["role"]),
            organization_id=current_user["organizationId"],
        ),
        "organization": _serialize_org(org_doc),
    }


@router.get("/members", response_model=list[UserOut])
async def list_members(
    current_user: dict = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
    db=Depends(get_database),
):
    """List all users belonging strictly to the caller's organization."""
    cursor = db["users"].find({"organizationId": current_user["organizationId"]}).sort("createdAt", 1)
    members = await cursor.to_list(length=200)
    return [_serialize_user(m) for m in members]


@router.post("/members", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_member(
    payload: CreateMemberRequest,
    current_user: dict = Depends(require_roles(Role.ADMIN)),
    db=Depends(get_database),
):
    """Invite/create a new user inside the admin's organization."""
    existing = await db["users"].find_one({"email": payload.email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    now = datetime.now(timezone.utc)
    user_oid = ObjectId()
    user_doc = {
        "_id": user_oid,
        "name": payload.name.strip(),
        "email": payload.email,
        "passwordHash": hash_password(payload.password),
        "role": payload.role.value,
        "organizationId": current_user["organizationId"],
        "isActive": True,
        "refreshTokenHash": None,
        "createdAt": now,
        "updatedAt": now,
    }
    await db["users"].insert_one(user_doc)

    await record_audit_log(
        db,
        organization_id=current_user["organizationId"],
        actor_id=current_user["id"],
        action="member.create",
        resource_type="user",
        resource_id=str(user_oid),
        metadata={"email": payload.email, "role": payload.role.value},
    )
    return _serialize_user(user_doc)


@router.patch("/members/{member_id}/role", response_model=UserOut)
async def update_member_role(
    member_id: str,
    payload: UpdateMemberRoleRequest,
    current_user: dict = Depends(require_roles(Role.ADMIN)),
    db=Depends(get_database),
):
    """Update a team member's RBAC role within the same organization."""
    member_doc = await find_tenant_record_or_404(
        db,
        "users",
        member_id,
        current_user["organizationId"],
        label="member",
    )
    await db["users"].update_one(
        {"_id": member_doc["_id"], "organizationId": current_user["organizationId"]},
        {"$set": {"role": payload.role.value, "updatedAt": datetime.now(timezone.utc)}},
    )
    member_doc["role"] = payload.role.value
    return _serialize_user(member_doc)
