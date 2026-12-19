"""Tenant-isolated Knowledge Base document management endpoints."""

from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from pydantic import BaseModel, Field

from app.api.deps import (
    OrgContext,
    get_embedding_service,
    get_repository,
    get_storage_service,
    get_vector_store,
    require_permission,
)
from app.core.exceptions import NotFoundError
from app.core.security import Permission
from app.rag.extractors import extract_text_from_bytes
from app.rag.pipeline import build_chunk_records
from app.schemas.documents import DocumentCreate, DocumentResponse, DocumentUpdate
from app.services.audit import record_audit
from app.services.embeddings import EmbeddingService
from app.services.repository import Repository
from app.services.storage import StorageService, build_storage_path
from app.services.vector_store import VectorStoreService


class DocumentIngestRequest(BaseModel):
    raw_text: str = Field(min_length=1)
    page_number: int | None = Field(default=None, ge=1)


router = APIRouter(prefix="/organizations/{org_id}/documents", tags=["documents"])


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    department: str | None = Query(default=None),
    ctx: OrgContext = Depends(require_permission(Permission.DOCUMENTS_READ)),
    repo: Repository = Depends(get_repository),
) -> list[DocumentResponse]:
    docs = repo.list_documents(ctx.organization_id, department=department)
    return [DocumentResponse(**d) for d in docs]


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def create_document(
    payload: DocumentCreate,
    ctx: OrgContext = Depends(require_permission(Permission.DOCUMENTS_UPLOAD)),
    repo: Repository = Depends(get_repository),
) -> DocumentResponse:
    """Register document metadata (used directly or before uploading file bytes)."""
    doc_id = str(uuid4())
    storage_path = build_storage_path(ctx.organization_id, doc_id, payload.filename)
    doc = repo.create_document(
        {
            "id": doc_id,
            "organization_id": ctx.organization_id,
            "uploaded_by": ctx.user.id,
            "title": payload.title,
            "filename": payload.filename,
            "storage_path": storage_path,
            "mime_type": payload.mime_type,
            "file_size_bytes": payload.file_size_bytes,
            "department": payload.department,
            "category": payload.category,
            "status": "pending",
            "chunk_count": 0,
            "error_message": None,
            "metadata": payload.metadata,
        }
    )
    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="document.uploaded",
        resource_type="document",
        resource_id=doc["id"],
        details={"filename": doc["filename"], "department": doc["department"]},
    )
    return DocumentResponse(**doc)


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document_file(
    file: UploadFile = File(...),
    title: str = Form(...),
    department: str = Form(default="General"),
    category: str = Form(default="Policy"),
    ctx: OrgContext = Depends(require_permission(Permission.DOCUMENTS_UPLOAD)),
    repo: Repository = Depends(get_repository),
    storage: StorageService = Depends(get_storage_service),
    vectors: VectorStoreService = Depends(get_vector_store),
    embeddings: EmbeddingService = Depends(get_embedding_service),
) -> DocumentResponse:
    """Upload binary to Supabase Storage, insert document row FIRST (for FK), then index chunks."""
    content = await file.read()
    doc_id = str(uuid4())
    filename = file.filename or "document.pdf"
    mime_type = file.content_type or "application/octet-stream"
    storage_path = build_storage_path(ctx.organization_id, doc_id, filename)

    storage_result = storage.upload_bytes(storage_path, content, mime_type)

    extracted_text, extract_note = extract_text_from_bytes(filename, content)
    is_csv = filename.lower().endswith(".csv")
    metadata: dict = {
        "storage_status": storage_result["status"],
        "extraction_note": extract_note,
    }

    initial_status = "pending"
    if is_csv and extracted_text:
        metadata["csv_text"] = extracted_text
        initial_status = "indexed"
    elif extracted_text:
        initial_status = "processing"

    # IMPORTANT: Insert parent row into `documents` BEFORE inserting child rows into
    # `document_chunks` so the Postgres foreign key constraint (document_id -> documents.id) succeeds.
    doc = repo.create_document(
        {
            "id": doc_id,
            "organization_id": ctx.organization_id,
            "uploaded_by": ctx.user.id,
            "title": title,
            "filename": filename,
            "storage_path": storage_path,
            "mime_type": mime_type,
            "file_size_bytes": len(content),
            "department": department,
            "category": category,
            "status": initial_status,
            "chunk_count": 0,
            "error_message": None,
            "metadata": metadata,
        }
    )

    chunk_count = 0
    final_status = initial_status
    error_message = None

    if not is_csv and extracted_text:
        try:
            chunk_records = build_chunk_records(
                extracted_text,
                organization_id=ctx.organization_id,
                document_id=doc_id,
                filename=filename,
                department=department,
                category=category,
            )
            embedded_vectors = embeddings.embed_texts([c["content"] for c in chunk_records])
            if embedded_vectors:
                for chunk, vec in zip(chunk_records, embedded_vectors):
                    chunk["embedding"] = vec
            index_res = vectors.upsert_document_chunks(ctx.organization_id, doc_id, chunk_records)
            chunk_count = index_res["indexed_chunks"]
            final_status = "indexed"
            metadata["vector_backend"] = index_res["status"]
            metadata["embeddings_generated"] = bool(embedded_vectors)
        except Exception as exc:
            final_status = "failed"
            error_message = str(exc)[:500]
            metadata["index_error"] = error_message

        doc = repo.update_document(
            ctx.organization_id,
            doc_id,
            {
                "status": final_status,
                "chunk_count": chunk_count,
                "error_message": error_message,
                "metadata": metadata,
            },
        ) or doc

    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="document.uploaded",
        resource_type="document",
        resource_id=doc["id"],
        details={
            "filename": filename,
            "department": department,
            "size_bytes": len(content),
            "status": final_status,
            "chunk_count": chunk_count,
        },
    )
    return DocumentResponse(**doc)


@router.get("/{doc_id}", response_model=DocumentResponse)
def get_document(
    doc_id: str,
    ctx: OrgContext = Depends(require_permission(Permission.DOCUMENTS_READ)),
    repo: Repository = Depends(get_repository),
) -> DocumentResponse:
    doc = repo.get_document(ctx.organization_id, doc_id)
    if not doc:
        raise NotFoundError("Document not found in this organization.")
    return DocumentResponse(**doc)


@router.patch("/{doc_id}", response_model=DocumentResponse)
def update_document(
    doc_id: str,
    payload: DocumentUpdate,
    ctx: OrgContext = Depends(require_permission(Permission.DOCUMENTS_UPDATE)),
    repo: Repository = Depends(get_repository),
) -> DocumentResponse:
    updates = payload.model_dump(exclude_none=True)
    updated = repo.update_document(ctx.organization_id, doc_id, updates)
    if not updated:
        raise NotFoundError("Document not found in this organization.")
    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="document.updated",
        resource_type="document",
        resource_id=doc_id,
        details={"updated_fields": list(updates.keys())},
    )
    return DocumentResponse(**updated)


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    doc_id: str,
    ctx: OrgContext = Depends(require_permission(Permission.DOCUMENTS_DELETE)),
    repo: Repository = Depends(get_repository),
    storage: StorageService = Depends(get_storage_service),
    vectors: VectorStoreService = Depends(get_vector_store),
) -> Response:
    deleted = repo.delete_document(ctx.organization_id, doc_id)
    if not deleted:
        raise NotFoundError("Document not found in this organization.")

    # Clean up corresponding Storage object & pgvector chunks inside tenant boundary.
    storage.delete_file(deleted["storage_path"])
    vectors.delete_document_vectors(ctx.organization_id, doc_id)

    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="document.deleted",
        resource_type="document",
        resource_id=doc_id,
        details={"filename": deleted["filename"], "storage_path": deleted["storage_path"]},
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{doc_id}/ingest", response_model=DocumentResponse)
def ingest_document_text(
    doc_id: str,
    payload: DocumentIngestRequest,
    ctx: OrgContext = Depends(require_permission(Permission.DOCUMENTS_UPDATE)),
    repo: Repository = Depends(get_repository),
    vectors: VectorStoreService = Depends(get_vector_store),
    embeddings: EmbeddingService = Depends(get_embedding_service),
) -> DocumentResponse:
    """Clean, chunk, and index extracted document text into tenant-isolated pgvector."""
    doc = repo.get_document(ctx.organization_id, doc_id)
    if not doc:
        raise NotFoundError("Document not found in this organization.")

    chunk_records = build_chunk_records(
        payload.raw_text,
        organization_id=ctx.organization_id,
        document_id=doc_id,
        filename=doc["filename"],
        department=doc["department"],
        category=doc["category"],
        page_number=payload.page_number,
    )
    embedded_vectors = embeddings.embed_texts([c["content"] for c in chunk_records])
    if embedded_vectors:
        for chunk, vec in zip(chunk_records, embedded_vectors):
            chunk["embedding"] = vec
    result = vectors.upsert_document_chunks(ctx.organization_id, doc_id, chunk_records)

    updated = repo.update_document(
        ctx.organization_id,
        doc_id,
        {
            "status": "indexed",
            "chunk_count": result["indexed_chunks"],
            "error_message": None,
            "metadata": {
                **(doc.get("metadata") or {}),
                "vector_backend": result["status"],
                "embeddings_generated": bool(embedded_vectors),
            },
        },
    )
    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="document.ingested",
        resource_type="document",
        resource_id=doc_id,
        details={"chunk_count": result["indexed_chunks"], "backend": result["status"]},
    )
    return DocumentResponse(**updated)
