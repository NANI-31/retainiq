"""Pydantic v2 request and response schemas for multi-tenant authentication and RBAC."""

from datetime import datetime
import re

from pydantic import BaseModel, Field, field_validator

from app.core.constants import Role

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(value: str) -> str:
    cleaned = value.strip().lower()
    if not EMAIL_REGEX.match(cleaned):
        raise ValueError("Please provide a valid email address.")
    return cleaned


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str
    password: str = Field(..., min_length=8, max_length=128)
    organization_name: str = Field(..., min_length=2, max_length=100)
    seed_demo: bool = True

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        return _normalize_email(v)


class LoginRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        return _normalize_email(v)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10)


class CreateMemberRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str
    password: str = Field(..., min_length=8, max_length=128)
    role: Role = Role.MEMBER

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        return _normalize_email(v)


class UpdateMemberRoleRequest(BaseModel):
    role: Role


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    role: Role
    organization_id: str


class OrganizationOut(BaseModel):
    id: str
    name: str
    slug: str
    active_model_version: str = "retainiq_baseline_v1"
    decision_threshold: float = 0.35


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthSessionOut(BaseModel):
    user: UserOut
    organization: OrganizationOut
    tokens: TokenPair


class AuditLogOut(BaseModel):
    id: str
    organization_id: str
    actor_id: str
    action: str
    resource_type: str
    resource_id: str
    metadata: dict
    timestamp: datetime
