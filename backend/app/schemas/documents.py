"""Knowledge base document schemas."""

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field

DocumentStatus = Literal["pending", "processing", "indexed", "failed"]


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    filename: str = Field(min_length=1, max_length=255)
    mime_type: str = "application/pdf"
    file_size_bytes: int = Field(default=0, ge=0)
    department: str = Field(default="General", max_length=80)
    category: str = Field(default="Policy", max_length=80)
    metadata: dict[str, Any] = {}


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    department: str | None = Field(default=None, max_length=80)
    category: str | None = Field(default=None, max_length=80)
    status: DocumentStatus | None = None
    metadata: dict[str, Any] | None = None


class DocumentResponse(BaseModel):
    id: str
    organization_id: str
    uploaded_by: str | None = None
    title: str
    filename: str
    storage_path: str
    mime_type: str
    file_size_bytes: int
    department: str
    category: str
    status: DocumentStatus
    chunk_count: int
    error_message: str | None = None
    metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime

