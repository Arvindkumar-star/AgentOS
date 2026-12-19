"""Organization member management, invite emails, & RBAC enforcement endpoints."""

from uuid import uuid4

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import OrgContext, get_email_service, get_repository, require_permission
from app.core.config import Settings, get_settings
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import OrgRole, Permission, can_assign_role, can_remove_member
from app.db.supabase import get_supabase_admin
from app.schemas.members import MemberInviteRequest, MemberResponse, MemberRoleUpdateRequest
from app.services.audit import record_audit
from app.services.email_service import EmailService, format_invite_email
from app.services.repository import Repository

router = APIRouter(prefix="/organizations/{org_id}/members", tags=["members"])


@router.get("", response_model=list[MemberResponse])
def list_members(
    ctx: OrgContext = Depends(require_permission(Permission.USERS_READ)),
    repo: Repository = Depends(get_repository),
) -> list[MemberResponse]:
    return [MemberResponse(**m) for m in repo.list_org_members(ctx.organization_id)]


@router.post("", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
def invite_member(
    payload: MemberInviteRequest,
    ctx: OrgContext = Depends(require_permission(Permission.USERS_INVITE)),
    repo: Repository = Depends(get_repository),
    email_service: EmailService = Depends(get_email_service),
    settings: Settings = Depends(get_settings),
) -> MemberResponse:
    if not can_assign_role(ctx.role, payload.role):
        raise ForbiddenError(
            f"Role '{ctx.role.value}' cannot invite users with role '{payload.role.value}'. "
            "Only super_admin can assign admin or super_admin roles."
        )

    email_str = str(payload.email).lower().strip()
    display_name = payload.full_name.strip() or email_str.split("@")[0]

    user = repo.get_user_by_email(email_str)
    if not user:
        if settings.supabase_configured and repo.backend_name == "supabase":
            sb_admin = get_supabase_admin()
            if sb_admin is None:
                raise BadRequestError("Supabase admin client is not configured.")
            try:
                app_url = settings.cors_origin_list[0] if settings.cors_origin_list else "http://localhost:5173"
                invited = sb_admin.auth.admin.invite_user_by_email(
                    email_str,
                    {"data": {"full_name": display_name}, "redirect_to": app_url},
                )
                auth_user_id = str(invited.user.id)
                user = repo.upsert_user(user_id=auth_user_id, email=email_str, full_name=display_name)
            except Exception as exc:
                raise BadRequestError(
                    f"Could not create invited user account in Supabase Auth: {exc}"
                ) from exc
        else:
            user = repo.upsert_user(
                user_id=str(uuid4()),
                email=email_str,
                full_name=display_name,
            )

    if repo.get_membership(ctx.organization_id, user["id"]):
        raise ConflictError("User is already a member of this organization.")

    membership = repo.add_membership(
        org_id=ctx.organization_id,
        user_id=user["id"],
        role=payload.role,
        invited_by=ctx.user.id,
    )

    org = repo.get_organization(ctx.organization_id) or {}
    app_url = settings.cors_origin_list[0] if settings.cors_origin_list else "http://localhost:5173"
    subject, text_body, html_body = format_invite_email(
        org_name=org.get("name", "AgentOS"),
        inviter_name=ctx.user.full_name or ctx.user.email,
        role=payload.role.value,
        app_url=app_url,
    )
    email_delivery = email_service.send_email(
        to_email=email_str,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )

    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="member.invited",
        resource_type="organization_member",
        resource_id=membership["id"],
        details={
            "email": user["email"],
            "role": payload.role.value,
            "email_delivery": email_delivery,
        },
    )
    return MemberResponse(
        **membership,
        email=user["email"],
        full_name=user["full_name"],
    )


@router.patch("/{target_user_id}/role", response_model=MemberResponse)
def update_member_role(
    target_user_id: str,
    payload: MemberRoleUpdateRequest,
    ctx: OrgContext = Depends(require_permission(Permission.USERS_MANAGE_ADMINS)),
    repo: Repository = Depends(get_repository),
) -> MemberResponse:
    """Only super_admin can promote someone to admin or change existing admin roles."""
    if target_user_id == ctx.user.id:
        raise BadRequestError("You cannot change your own role to prevent accidental lockout.")

    existing = repo.get_membership(ctx.organization_id, target_user_id)
    if not existing:
        raise NotFoundError("Member not found in this organization.")

    previous_role = existing["role"]
    if not can_assign_role(ctx.role, payload.role):
        raise ForbiddenError("Insufficient privileges to assign this role.")

    updated = repo.update_membership_role(ctx.organization_id, target_user_id, payload.role)
    user = repo.get_user(target_user_id) or {"email": "", "full_name": ""}

    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="member.role_changed",
        resource_type="organization_member",
        resource_id=updated["id"],
        details={
            "target_user_id": target_user_id,
            "previous_role": previous_role,
            "new_role": payload.role.value,
        },
    )
    return MemberResponse(**updated, email=user["email"], full_name=user["full_name"])


@router.delete("/{target_user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    target_user_id: str,
    ctx: OrgContext = Depends(require_permission(Permission.USERS_INVITE)),
    repo: Repository = Depends(get_repository),
) -> Response:
    if target_user_id == ctx.user.id:
        raise BadRequestError("You cannot remove yourself from the organization.")

    existing = repo.get_membership(ctx.organization_id, target_user_id)
    if not existing:
        raise NotFoundError("Member not found in this organization.")

    target_role = OrgRole(existing["role"])
    if not can_remove_member(ctx.role, target_role):
        raise ForbiddenError(
            f"Role '{ctx.role.value}' cannot remove a member with role '{target_role.value}'."
        )

    repo.remove_membership(ctx.organization_id, target_user_id)
    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="member.removed",
        resource_type="organization_member",
        resource_id=existing["id"],
        details={"target_user_id": target_user_id, "removed_role": target_role.value},
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
