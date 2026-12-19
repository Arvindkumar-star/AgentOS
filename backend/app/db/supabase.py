"""Supabase client initialization.

Note:
- The backend service-role client bypasses RLS and MUST only be used after
  backend RBAC + tenant-isolation checks have succeeded.
- Never expose SUPABASE_SERVICE_ROLE_KEY to the frontend.
"""

from functools import lru_cache
from typing import Optional

from supabase import Client, create_client

from app.core.config import get_settings


@lru_cache
def get_supabase_admin() -> Optional[Client]:
    """Return a cached Supabase service-role client, or None if not configured."""
    settings = get_settings()
    if not settings.supabase_configured:
        return None
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


@lru_cache
def get_supabase_anon() -> Optional[Client]:
    """Return a cached Supabase anon client, or None if not configured."""
    settings = get_settings()
    if not (settings.supabase_url and settings.supabase_anon_key):
        return None
    return create_client(settings.supabase_url, settings.supabase_anon_key)

