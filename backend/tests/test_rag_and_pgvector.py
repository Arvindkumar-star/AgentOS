"""Tests for RAG text cleaning, chunking, citations, and tenant-isolated pgvector store."""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from app.api.deps import get_email_service, get_repository, get_vector_store
from app.core.config import Settings, get_settings
from app.main import create_app
from app.rag.pipeline import (
    ChunkingConfig,
    build_chunk_records,
    build_grounded_messages,
    chunk_text,
    clean_text,
    format_citations,
)
from app.services.email_service import EmailService
from app.services.repository import InMemoryRepository
from app.services.vector_store import VectorStoreService

TEST_JWT_SECRET = "test-only-super-secret-signing-key-min-32-bytes"


def make_token(user_id: str, email: str, full_name: str = "User") -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": user_id,
            "email": email,
            "aud": "authenticated",
            "exp": now + timedelta(hours=1),
            "iat": now,
            "user_metadata": {"full_name": full_name},
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


def test_clean_and_chunk_with_overlap():
    raw = "Page 1 of 3\n\nTravel   reimbursement   limit is 5000 per month.\n\n\n\nPage 2"
    cleaned = clean_text(raw)
    assert "Page 1 of 3" not in cleaned
    assert "Page 2" not in cleaned
    assert "Travel reimbursement limit is 5000 per month." == cleaned

    words = " ".join(f"w{i}" for i in range(120))
    chunks = chunk_text(words, config=ChunkingConfig(chunk_size_words=50, chunk_overlap_words=10))
    assert len(chunks) == 3
    # Confirm overlap preserves boundary words between chunk 1 and chunk 2
    c1_tail = chunks[0].split()[-10:]
    c2_head = chunks[1].split()[:10]
    assert c1_tail == c2_head


def test_pgvector_hybrid_search_is_strictly_tenant_isolated():
    settings = Settings(supabase_url="", supabase_service_role_key="", supabase_jwt_secret=TEST_JWT_SECRET)
    store = VectorStoreService(settings)

    chunks_a = build_chunk_records(
        "Maximum local travel reimbursement is INR 5000 per month.",
        organization_id="org-a",
        document_id="doc-a",
        filename="Expense_Policy.pdf",
        department="Finance",
        category="Policy",
        page_number=3,
    )
    chunks_a[0]["embedding"] = [1.0, 0.0, 0.0]

    chunks_b = build_chunk_records(
        "Maximum local travel reimbursement is INR 99999 per month.",
        organization_id="org-b",
        document_id="doc-b",
        filename="TechNova_Policy.pdf",
        department="Finance",
        category="Policy",
        page_number=1,
    )
    chunks_b[0]["embedding"] = [1.0, 0.0, 0.0]

    store.upsert_document_chunks("org-a", "doc-a", chunks_a)
    store.upsert_document_chunks("org-b", "doc-b", chunks_b)

    results_a = store.search(
        "org-a",
        "local travel reimbursement limit",
        query_embedding=[1.0, 0.0, 0.0],
        top_k=5,
        department="Finance",
    )
    assert len(results_a) == 1
    assert results_a[0]["document_id"] == "doc-a"
    assert "5000" in results_a[0]["content"]

    citations = format_citations(results_a)
    assert citations[0]["document"] == "Expense_Policy.pdf"
    assert citations[0]["page"] == 3

    messages = build_grounded_messages("What is the travel limit?", results_a)
    assert messages[0]["role"] == "system"
    assert "Expense_Policy.pdf, page 3" in messages[1]["content"]

    # Delete Org A vectors must never affect Org B
    store.delete_document_vectors("org-a", "doc-a")
    assert store.search("org-a", "travel reimbursement") == []
    assert len(store.search("org-b", "travel reimbursement")) == 1


def test_ingest_endpoint_rbac_and_cleanup():
    settings = Settings(
        supabase_url="",
        supabase_service_role_key="",
        supabase_jwt_secret=TEST_JWT_SECRET,
        smtp_user="",
        smtp_password="",
    )
    repo = InMemoryRepository()
    store = VectorStoreService(settings)

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_vector_store] = lambda: store
    app.dependency_overrides[get_email_service] = lambda: EmailService(settings)

    client = TestClient(app)
    owner_h = {"Authorization": f"Bearer {make_token('u-owner', 'owner@nexora.com', 'Owner')}"}
    member_h = {"Authorization": f"Bearer {make_token('u-member', 'member@nexora.com', 'Member')}"}

    org_id = client.post(
        "/api/v1/organizations",
        headers=owner_h,
        json={"name": "Nexora", "slug": "nexora"},
    ).json()["id"]
    client.get("/api/v1/auth/me", headers=member_h)
    client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=owner_h,
        json={"email": "member@nexora.com", "role": "member"},
    )

    doc_id = client.post(
        f"/api/v1/organizations/{org_id}/documents",
        headers=owner_h,
        json={"title": "Expense Policy", "filename": "Expense_Policy.pdf", "department": "Finance"},
    ).json()["id"]

    # Member cannot ingest
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/documents/{doc_id}/ingest",
            headers=member_h,
            json={"raw_text": "Local travel limit is 5000 INR.", "page_number": 3},
        ).status_code
        == 403
    )

    # Super admin ingests -> status indexed & chunk_count updated
    ingested = client.post(
        f"/api/v1/organizations/{org_id}/documents/{doc_id}/ingest",
        headers=owner_h,
        json={"raw_text": "Local travel limit is 5000 INR per month.", "page_number": 3},
    )
    assert ingested.status_code == 200
    assert ingested.json()["status"] == "indexed"
    assert ingested.json()["chunk_count"] == 1
    assert len(store.search(org_id, "travel limit")) == 1

    # Deleting document cleans up pgvector chunks too
    assert client.delete(f"/api/v1/organizations/{org_id}/documents/{doc_id}", headers=owner_h).status_code == 204
    assert store.search(org_id, "travel limit") == []

