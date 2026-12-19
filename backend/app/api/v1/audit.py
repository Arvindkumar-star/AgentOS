"""Audit log endpoints (admin / super_admin only, strictly tenant-isolated)."""

from fastapi import APIRouter, Depends, Query

from app.api.deps import OrgContext, get_repository, require_permission
from app.core.security import Permission
from app.schemas.workspace import AuditLogResponse
from app.services.repository import Repository

router = APIRouter(prefix="/organizations/{org_id}/audit-logs", tags=["audit"])


@router.get("", response_model=list[AuditLogResponse])
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    ctx: OrgContext = Depends(require_permission(Permission.AUDIT_READ)),
    repo: Repository = Depends(get_repository),
) -> list[AuditLogResponse]:
    return [AuditLogResponse(**row) for row in repo.list_audit_logs(ctx.organization_id, limit=limit)]

