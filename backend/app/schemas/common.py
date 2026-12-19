"""Shared schema types and context models."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict

from app.core.security import OrgRole


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class AuthenticatedUser(BaseModel):
    id: str
    email: str
    full_name: str = ""
    avatar_url: str | None = None


class MembershipSummary(BaseModel):
    id: str
    organization_id: str
    organization_name: str
    organization_slug: str
    role: OrgRole
    permissions: list[str]
    created_at: datetime


class MeResponse(BaseModel):
    user: AuthenticatedUser
    memberships: list[MembershipSummary]


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    storage_backend: str
    services: dict[str, bool]
    llm_provider: str
    timestamp: datetime


class MessageResponse(BaseModel):
    message: str
    details: dict[str, Any] = {}

