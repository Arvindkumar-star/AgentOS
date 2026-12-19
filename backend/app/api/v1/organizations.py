"""Organization creation, listing, settings, and agent configuration endpoints."""

from fastapi import APIRouter, Depends, status

from app.api.deps import OrgContext, get_current_user, get_org_context, get_repository, require_permission
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.security import OrgRole, Permission, list_permissions
from app.schemas.common import AuthenticatedUser, MembershipSummary
from app.schemas.organizations import (
    AgentConfigUpdate,
    OrganizationCreate,
    OrganizationResponse,
    OrganizationUpdate,
)
from app.services.audit import record_audit
from app.services.repository import Repository

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("", response_model=list[MembershipSummary])
def list_my_organizations(
    user: AuthenticatedUser = Depends(get_current_user),
    repo: Repository = Depends(get_repository),
) -> list[MembershipSummary]:
    return [
        MembershipSummary(
            id=m["id"],
            organization_id=m["organization_id"],
            organization_name=m["organization_name"],
            organization_slug=m["organization_slug"],
            role=OrgRole(m["role"]),
            permissions=list_permissions(m["role"]),
            created_at=m["created_at"],
        )
        for m in repo.list_user_memberships(user.id)
    ]


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: Repository = Depends(get_repository),
) -> OrganizationResponse:
    """Trusted organization-creation workflow: creator atomically becomes super_admin."""
    if repo.get_organization_by_slug(payload.slug):
        raise ConflictError(f"Organization slug '{payload.slug}' is already taken.")

    org = repo.create_organization(name=payload.name, slug=payload.slug, created_by=user.id)
    repo.add_membership(
        org_id=org["id"],
        user_id=user.id,
        role=OrgRole.SUPER_ADMIN,
        invited_by=user.id,
    )
    record_audit(
        repo,
        organization_id=org["id"],
        actor_user_id=user.id,
        action="org.created",
        resource_type="organization",
        resource_id=org["id"],
        details={"name": org["name"], "slug": org["slug"]},
    )
    return OrganizationResponse(**org)


@router.get("/{org_id}", response_model=OrganizationResponse)
def get_organization(
    ctx: OrgContext = Depends(get_org_context),
    repo: Repository = Depends(get_repository),
) -> OrganizationResponse:
    org = repo.get_organization(ctx.organization_id)
    if not org:
        raise NotFoundError("Organization not found.")
    return OrganizationResponse(**org)


@router.patch("/{org_id}", response_model=OrganizationResponse)
def update_organization(
    payload: OrganizationUpdate,
    ctx: OrgContext = Depends(require_permission(Permission.ORG_MANAGE_SETTINGS)),
    repo: Repository = Depends(get_repository),
) -> OrganizationResponse:
    org = repo.get_organization(ctx.organization_id)
    if not org:
        raise NotFoundError("Organization not found.")

    # Admin has limited settings access; renaming org requires super_admin.
    updates: dict = {}
    if payload.name is not None:
        if ctx.role != OrgRole.SUPER_ADMIN:
            raise ForbiddenError("Only a super_admin can rename the organization.")
        updates["name"] = payload.name
    if payload.settings is not None:
        updates["settings"] = {**org["settings"], **payload.settings}

    updated = repo.update_organization(ctx.organization_id, updates) if updates else org
    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="org.updated",
        resource_type="organization",
        resource_id=ctx.organization_id,
        details={"updated_fields": list(updates.keys())},
    )
    return OrganizationResponse(**updated)


@router.put("/{org_id}/agent-config", response_model=OrganizationResponse)
def update_agent_config(
    payload: AgentConfigUpdate,
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_CONFIGURE)),
    repo: Repository = Depends(get_repository),
) -> OrganizationResponse:
    updated = repo.update_organization(ctx.organization_id, {"agent_config": payload.agent_config})
    if not updated:
        raise NotFoundError("Organization not found.")
    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="agent_config.updated",
        resource_type="organization",
        resource_id=ctx.organization_id,
        details={"agents": list(payload.agent_config.keys())},
    )
    return OrganizationResponse(**updated)

