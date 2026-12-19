"""Organization and agent configuration schemas."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9-]+$")


class OrganizationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    settings: dict[str, Any] | None = None


class AgentConfigUpdate(BaseModel):
    agent_config: dict[str, Any]


class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    settings: dict[str, Any]
    agent_config: dict[str, Any]
    created_by: str | None = None
    created_at: datetime
    updated_at: datetime

