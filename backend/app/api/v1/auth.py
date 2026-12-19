"""Authentication profile & safe registration endpoints."""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_repository
from app.core.exceptions import ForbiddenError
from app.core.security import OrgRole, list_permissions
from app.schemas.auth import RegisterRequest
from app.schemas.common import AuthenticatedUser, MeResponse, MembershipSummary
from app.services.repository import Repository

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", response_model=MeResponse)
def get_me(
    user: AuthenticatedUser = Depends(get_current_user),
    repo: Repository = Depends(get_repository),
) -> MeResponse:
    raw_memberships = repo.list_user_memberships(user.id)
    memberships = [
        MembershipSummary(
            id=m["id"],
            organization_id=m["organization_id"],
            organization_name=m["organization_name"],
            organization_slug=m["organization_slug"],
            role=OrgRole(m["role"]),
            permissions=list_permissions(m["role"]),
            created_at=m["created_at"],
        )
        for m in raw_memberships
    ]
    return MeResponse(user=user, memberships=memberships)


@router.post("/register", response_model=AuthenticatedUser)
def register_profile(
    payload: RegisterRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: Repository = Depends(get_repository),
) -> AuthenticatedUser:
    """Register/sync the authenticated user's profile.

    Security rule: Users can NEVER self-select 'admin' or 'super_admin' during registration.
    """
    if payload.role is not None and payload.role.lower() != OrgRole.MEMBER.value:
        raise ForbiddenError(
            "Self-assigning an elevated role during registration is forbidden. "
            "New users always register as 'member' by default."
        )

    saved = repo.upsert_user(
        user_id=user.id,
        email=user.email or str(payload.email),
        full_name=payload.full_name,
    )
    return AuthenticatedUser(
        id=saved["id"],
        email=saved["email"],
        full_name=saved["full_name"],
        avatar_url=saved.get("avatar_url"),
    )

