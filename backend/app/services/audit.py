"""Audit logging helper for security-sensitive operations."""

from typing import Any

from app.services.repository import Repository


def record_audit(
    repo: Repository,
    *,
    organization_id: str,
    actor_user_id: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return repo.create_audit_log(
        {
            "organization_id": organization_id,
            "actor_user_id": actor_user_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": details or {},
        }
    )

