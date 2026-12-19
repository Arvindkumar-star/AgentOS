"""RBAC roles, permission matrix, and Supabase JWT verification.

Matches the foundational RBAC specification in the AgentOS design document:
- super_admin: full control over organization, settings, admins, members, knowledge, agents, audits
- admin: manage users (members only), knowledge, datasets, agent config, view audits, limited org settings
- member: use AI workforce and view permitted resources/reports only
"""

from enum import Enum
from functools import lru_cache
from typing import Any

import jwt
from fastapi import HTTPException, status
from jwt import PyJWKClient

from app.core.config import Settings


class OrgRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    MEMBER = "member"


class Permission(str, Enum):
    ORG_CREATE = "org:create"
    ORG_MANAGE_SETTINGS = "org:manage_settings"
    ORG_MANAGE_FULL_SETTINGS = "org:manage_full_settings"
    ORG_DELETE = "org:delete"
    USERS_READ = "users:read"
    USERS_INVITE = "users:invite"
    USERS_MANAGE_ADMINS = "users:manage_admins"
    DOCUMENTS_READ = "documents:read"
    DOCUMENTS_UPLOAD = "documents:upload"
    DOCUMENTS_UPDATE = "documents:update"
    DOCUMENTS_DELETE = "documents:delete"
    DATASETS_MANAGE = "datasets:manage"
    AGENTS_USE = "agents:use"
    AGENTS_CONFIGURE = "agents:configure"
    REPORTS_READ = "reports:read"
    REPORTS_DELETE = "reports:delete"
    APPROVALS_DECIDE = "approvals:decide"
    AUDIT_READ = "audit:read"


ROLE_PERMISSIONS: dict[OrgRole, frozenset[Permission]] = {
    OrgRole.SUPER_ADMIN: frozenset(Permission),
    OrgRole.ADMIN: frozenset(
        {
            Permission.ORG_MANAGE_SETTINGS,
            Permission.USERS_READ,
            Permission.USERS_INVITE,
            Permission.DOCUMENTS_READ,
            Permission.DOCUMENTS_UPLOAD,
            Permission.DOCUMENTS_UPDATE,
            Permission.DOCUMENTS_DELETE,
            Permission.DATASETS_MANAGE,
            Permission.AGENTS_USE,
            Permission.AGENTS_CONFIGURE,
            Permission.REPORTS_READ,
            Permission.REPORTS_DELETE,
            Permission.APPROVALS_DECIDE,
            Permission.AUDIT_READ,
        }
    ),
    OrgRole.MEMBER: frozenset(
        {
            Permission.USERS_READ,
            Permission.DOCUMENTS_READ,
            Permission.AGENTS_USE,
            Permission.REPORTS_READ,
        }
    ),
}


def has_permission(role: OrgRole | str, permission: Permission) -> bool:
    """Return True if the given role includes the requested permission."""
    try:
        parsed_role = OrgRole(role)
    except ValueError:
        return False
    return permission in ROLE_PERMISSIONS[parsed_role]


def list_permissions(role: OrgRole | str) -> list[str]:
    """Return sorted permission strings for a role."""
    try:
        parsed_role = OrgRole(role)
    except ValueError:
        return []
    return sorted(p.value for p in ROLE_PERMISSIONS[parsed_role])


def can_assign_role(actor_role: OrgRole, target_role: OrgRole) -> bool:
    """Prevent privilege escalation when inviting or changing a user's role.

    - super_admin may assign any role (super_admin, admin, member).
    - admin may only assign member.
    - member cannot assign roles.
    """
    if actor_role == OrgRole.SUPER_ADMIN:
        return True
    if actor_role == OrgRole.ADMIN:
        return target_role == OrgRole.MEMBER
    return False


def can_remove_member(actor_role: OrgRole, target_current_role: OrgRole) -> bool:
    """Prevent admins from removing fellow admins or super_admins."""
    if actor_role == OrgRole.SUPER_ADMIN:
        return True
    if actor_role == OrgRole.ADMIN:
        return target_current_role == OrgRole.MEMBER
    return False


@lru_cache(maxsize=4)
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url, cache_keys=True)


def decode_supabase_jwt(token: str, settings: Settings) -> dict[str, Any]:
    """Verify and decode a Supabase Auth JWT access token.

    Supports both:
    - Modern asymmetric keys (ES256 / RS256) verified via Supabase JWKS endpoint.
    - Legacy symmetric HS256 keys verified via SUPABASE_JWT_SECRET.

    Security rule: Never fall back to unverified decoding.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is missing.",
        )

    try:
        header = jwt.get_unverified_header(token)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token header.",
        ) from exc

    alg = str(header.get("alg") or "HS256").upper()

    try:
        if alg in ("ES256", "RS256", "EdDSA") and settings.supabase_url:
            jwks_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
            signing_key = _get_jwks_client(jwks_url).get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=[alg],
                audience="authenticated",
                options={"verify_aud": True, "verify_exp": True},
            )
        else:
            if not settings.supabase_jwt_secret:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Authentication secret (SUPABASE_JWT_SECRET) is not configured on the backend.",
                )
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
                options={"verify_aud": True, "verify_exp": True},
            )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
        ) from exc
    except HTTPException:
        raise
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc

    if not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is missing user subject (sub).",
        )
    return payload

