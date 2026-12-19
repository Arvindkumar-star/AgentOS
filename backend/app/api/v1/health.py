"""Health and service readiness endpoint (never exposes secrets)."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.api.deps import get_email_service, get_embedding_service, get_repository
from app.services.email_service import EmailService
from app.services.embeddings import EmbeddingService
from app.core.config import Settings, get_settings
from app.schemas.common import HealthResponse
from app.services.repository import Repository

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    settings: Settings = Depends(get_settings),
    repo: Repository = Depends(get_repository),
    embeddings: EmbeddingService = Depends(get_embedding_service),
    email: EmailService = Depends(get_email_service),
) -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.app_env,
        storage_backend=repo.backend_name,
        services={
            "supabase": settings.supabase_configured,
            "pgvector": settings.pgvector_configured,
            "embeddings": embeddings.package_installed,
            "jwt_secret": bool(settings.supabase_jwt_secret),
            "llm": settings.llm_configured,
            "email": email.configured,
            "langsmith": bool(settings.langchain_tracing_v2 and settings.langchain_api_key),
        },
        llm_provider=settings.llm_provider,
        timestamp=datetime.now(timezone.utc),
    )
