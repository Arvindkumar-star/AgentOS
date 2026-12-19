"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1 import audit, auth, documents, health, members, organizations, workspace

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(organizations.router)
api_router.include_router(members.router)
api_router.include_router(documents.router)
api_router.include_router(workspace.router)
api_router.include_router(audit.router)

