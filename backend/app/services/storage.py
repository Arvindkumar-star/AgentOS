"""Supabase Storage service for tenant-isolated company documents."""

import re
from pathlib import Path

from app.core.config import Settings
from app.db.supabase import get_supabase_admin


def sanitize_filename(filename: str) -> str:
    """Strip path components and unsafe characters from uploaded filenames."""
    base = Path(filename).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned or "document.pdf"


def build_storage_path(org_id: str, document_id: str, filename: str) -> str:
    """Build deterministic tenant-prefixed storage path: {org_id}/{doc_id}_{filename}."""
    return f"{org_id}/{document_id}_{sanitize_filename(filename)}"


class StorageService:
    def __init__(self, settings: Settings) -> None:
        self.bucket = settings.supabase_storage_bucket
        self.client = get_supabase_admin() if settings.supabase_configured else None

    @property
    def configured(self) -> bool:
        return self.client is not None

    def upload_bytes(self, storage_path: str, content: bytes, mime_type: str) -> dict[str, str]:
        if not self.client:
            return {"status": "deferred", "path": storage_path}
        self.client.storage.from_(self.bucket).upload(
            path=storage_path,
            file=content,
            file_options={"content-type": mime_type, "upsert": "true"},
        )
        return {"status": "uploaded", "path": storage_path}

    def delete_file(self, storage_path: str) -> dict[str, str]:
        if not self.client:
            return {"status": "deferred", "path": storage_path}
        self.client.storage.from_(self.bucket).remove([storage_path])
        return {"status": "deleted", "path": storage_path}

