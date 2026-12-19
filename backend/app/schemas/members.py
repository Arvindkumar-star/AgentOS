"""Organization member & role management schemas."""

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

from app.core.security import OrgRole


class MemberInviteRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(default="", max_length=120)
    role: OrgRole = OrgRole.MEMBER


class MemberRoleUpdateRequest(BaseModel):
    role: OrgRole


class MemberResponse(BaseModel):
    id: str
    organization_id: str
    user_id: str
    email: str
    full_name: str
    role: OrgRole
    invited_by: str | None = None
    created_at: datetime
    updated_at: datetime

