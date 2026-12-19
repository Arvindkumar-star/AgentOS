"""FastAPI dependencies enforcing authentication, RBAC, and tenant isolation.

Security rule: Every protected endpoint verifies identity and organization
membership/role on the backend — never trust frontend flags or LLM outputs.
"""

from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

from fastapi import Depends, Header, Path

from app.core.config import Settings, get_settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import OrgRole, Permission, decode_supabase_jwt, has_permission
from app.db.supabase import get_supabase_admin
from app.schemas.common import AuthenticatedUser
from app.services.email_service import EmailService
from app.services.embeddings import EmbeddingService
from app.services.llm import GroqLLMService
from app.services.repository import InMemoryRepository, Repository, SupabaseRepository
from app.services.storage import StorageService
from app.services.vector_store import VectorStoreService


@lru_cache
def _get_in_memory_repo() -> InMemoryRepository:
    return InMemoryRepository()


def get_repository(settings: Settings = Depends(get_settings)) -> Repository:
    if settings.supabase_configured:
        client = get_supabase_admin()
        if client is not None:
            return SupabaseRepository(client)
    return _get_in_memory_repo()


def get_storage_service(settings: Settings = Depends(get_settings)) -> StorageService:
    return StorageService(settings)


@lru_cache
def _get_in_memory_vector_store() -> VectorStoreService:
    return VectorStoreService(get_settings())


@lru_cache
def _get_embedding_service_singleton() -> EmbeddingService:
    return EmbeddingService(get_settings())


def get_embedding_service() -> EmbeddingService:
    return _get_embedding_service_singleton()


def get_vector_store(
    settings: Settings = Depends(get_settings),
    embeddings: EmbeddingService = Depends(get_embedding_service),
) -> VectorStoreService:
    if settings.supabase_configured:
        return VectorStoreService(settings, embedding_service=embeddings)
    return _get_in_memory_vector_store()


def get_llm_service(settings: Settings = Depends(get_settings)) -> GroqLLMService:
    return GroqLLMService(settings)


def get_email_service(settings: Settings = Depends(get_settings)) -> EmailService:
    return EmailService(settings)


def get_current_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    repo: Repository = Depends(get_repository),
) -> AuthenticatedUser:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError("Missing or invalid Authorization Bearer header.")

    token = authorization.split(" ", 1)[1].strip()
    payload = decode_supabase_jwt(token, settings)

    user_id = str(payload["sub"])
    email = str(payload.get("email") or "").lower().strip()
    user_meta = payload.get("user_metadata") or {}
    full_name = str(user_meta.get("full_name") or (email.split("@")[0] if email else "User"))

    stored = repo.get_user(user_id)
    if not stored and email:
        stored = repo.upsert_user(user_id=user_id, email=email, full_name=full_name)

    return AuthenticatedUser(
        id=user_id,
        email=stored["email"] if stored else email,
        full_name=stored["full_name"] if stored else full_name,
        avatar_url=stored.get("avatar_url") if stored else None,
    )


@dataclass(frozen=True)
class OrgContext:
    user: AuthenticatedUser
    organization_id: str
    role: OrgRole


def get_org_context(
    org_id: str = Path(..., description="Target organization ID"),
    user: AuthenticatedUser = Depends(get_current_user),
    repo: Repository = Depends(get_repository),
) -> OrgContext:
    membership = repo.get_membership(org_id=org_id, user_id=user.id)
    if not membership:
        raise ForbiddenError("You are not a member of this organization.")

    try:
        role = OrgRole(membership["role"])
    except ValueError as exc:
        raise ForbiddenError("Invalid organization role configuration.") from exc

    return OrgContext(user=user, organization_id=org_id, role=role)


def require_permission(permission: Permission) -> Callable[..., OrgContext]:
    """Dependency factory enforcing both tenant membership and role permission."""

    def _checker(ctx: OrgContext = Depends(get_org_context)) -> OrgContext:
        if not has_permission(ctx.role, permission):
            raise ForbiddenError(
                f"Role '{ctx.role.value}' does not have required permission '{permission.value}'."
            )
        return ctx

    return _checker

