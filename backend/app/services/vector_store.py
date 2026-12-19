"""Tenant-isolated vector store backed by Supabase pgvector (`document_chunks`).

Uses a single Supabase PostgreSQL database for relational data, Auth, Storage,
full-text keyword search, and pgvector semantic retrieval — no second DB needed.
Includes an in-memory fallback for unit tests and local zero-credential dev.
"""

from __future__ import annotations

import math
import re
from copy import deepcopy
from typing import Any
from uuid import uuid4

from app.core.config import Settings
from app.db.supabase import get_supabase_admin

_WORD_RE = re.compile(r"[a-z0-9]+")
_STOP_WORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
        "for", "from", "how", "in", "is", "it", "many", "must", "of", "on",
        "or", "our", "per", "the", "this", "to", "what", "when", "where",
        "which", "who", "with", "within", "your",
    }
)


def _tokenize(text: str) -> set[str]:
    return {w for w in _WORD_RE.findall((text or "").lower()) if w not in _STOP_WORDS}


def _cosine_similarity(a: list[float] | None, b: list[float] | None) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class VectorStoreService:
    """Supabase pgvector service with strict `organization_id` isolation."""

    def __init__(self, settings: Settings, embedding_service: Any = None) -> None:
        self.table = settings.pgvector_table
        self.dimensions = settings.embedding_dimensions
        self.embedding_service = embedding_service
        self.client = get_supabase_admin() if settings.supabase_configured else None
        self.configured = self.client is not None
        self._memory_chunks: list[dict[str, Any]] = []

    def upsert_document_chunks(
        self,
        organization_id: str,
        document_id: str,
        chunks: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Insert/replace chunks for a document inside its tenant boundary."""
        if not organization_id:
            raise ValueError("organization_id is required for tenant-isolated vector indexing.")

        # Auto-compute 384-dim embeddings if EmbeddingService is available and not provided
        if self.embedding_service is not None:
            missing_idx = [i for i, c in enumerate(chunks) if not c.get("embedding")]
            if missing_idx:
                texts = [chunks[i]["content"] for i in missing_idx]
                vectors = self.embedding_service.embed_texts(texts)
                if vectors:
                    for i, vec in zip(missing_idx, vectors):
                        chunks[i]["embedding"] = vec

        rows: list[dict[str, Any]] = []
        for idx, chunk in enumerate(chunks):
            rows.append(
                {
                    "id": chunk.get("id") or str(uuid4()),
                    "organization_id": organization_id,
                    "document_id": document_id,
                    "chunk_index": chunk.get("chunk_index", idx),
                    "content": chunk["content"],
                    "page_number": chunk.get("page_number"),
                    "department": chunk.get("department", "General"),
                    "category": chunk.get("category", "Policy"),
                    "metadata": chunk.get("metadata") or {},
                    "embedding": chunk.get("embedding"),
                }
            )

        if self.client is not None:
            # Remove stale chunks for this document before inserting refreshed ones.
            (
                self.client.table(self.table)
                .delete()
                .eq("organization_id", organization_id)
                .eq("document_id", document_id)
                .execute()
            )
            if rows:
                self.client.table(self.table).insert(rows).execute()
            return {"status": "indexed_pgvector", "indexed_chunks": len(rows)}

        # In-memory fallback (for tests & zero-credential local dev)
        self._memory_chunks = [
            c
            for c in self._memory_chunks
            if not (c["organization_id"] == organization_id and c["document_id"] == document_id)
        ]
        self._memory_chunks.extend(deepcopy(rows))
        return {"status": "indexed_memory", "indexed_chunks": len(rows)}

    def delete_document_vectors(self, organization_id: str, document_id: str) -> dict[str, Any]:
        """Delete all pgvector chunks belonging to a document inside the tenant boundary."""
        if not organization_id:
            raise ValueError("organization_id is required for tenant-isolated vector deletion.")

        if self.client is not None:
            (
                self.client.table(self.table)
                .delete()
                .eq("organization_id", organization_id)
                .eq("document_id", document_id)
                .execute()
            )
            return {"status": "deleted_pgvector", "document_id": document_id}

        before = len(self._memory_chunks)
        self._memory_chunks = [
            c
            for c in self._memory_chunks
            if not (c["organization_id"] == organization_id and c["document_id"] == document_id)
        ]
        return {
            "status": "deleted_memory",
            "document_id": document_id,
            "deleted_chunks": before - len(self._memory_chunks),
        }

    def search(
        self,
        organization_id: str,
        query: str,
        query_embedding: list[float] | None = None,
        top_k: int = 5,
        department: str | None = None,
        semantic_weight: float = 0.65,
        keyword_weight: float = 0.35,
    ) -> list[dict[str, Any]]:
        """Tenant-isolated hybrid search (semantic cosine + keyword overlap/FTS)."""
        if not organization_id:
            raise ValueError("organization_id is required for tenant-isolated search.")

        if query_embedding is None and self.embedding_service is not None:
            query_embedding = self.embedding_service.embed_query(query)

        if self.client is not None and query_embedding is not None:
            resp = self.client.rpc(
                "match_document_chunks",
                {
                    "target_org_id": organization_id,
                    "query_text": query,
                    "query_embedding": query_embedding,
                    "match_count": top_k,
                    "target_department": department,
                    "semantic_weight": semantic_weight,
                    "keyword_weight": keyword_weight,
                },
            ).execute()
            return resp.data or []

        if self.client is not None:
            # Keyword-only Supabase fallback (Postgres full-text search) when embeddings aren't installed yet.
            db_query = (
                self.client.table(self.table)
                .select("id,document_id,chunk_index,content,page_number,department,category,metadata")
                .eq("organization_id", organization_id)
            )
            if department:
                db_query = db_query.eq("department", department)
            rows = db_query.limit(200).execute().data or []
            query_tokens = _tokenize(query)
            scored_db: list[dict[str, Any]] = []
            for row in rows:
                doc_tokens = _tokenize(row.get("content", ""))
                overlap = len(query_tokens & doc_tokens)
                kw_score = overlap / len(query_tokens) if query_tokens else 0.0
                if (overlap >= 2 or kw_score >= 0.34) and kw_score > 0:
                    scored_db.append(
                        {
                            **row,
                            "semantic_score": 0.0,
                            "keyword_score": round(kw_score, 4),
                            "combined_score": round(kw_score, 4),
                        }
                    )
            scored_db.sort(key=lambda r: r["combined_score"], reverse=True)
            return scored_db[:top_k]

        # Fallback: tenant-scoped hybrid scoring over in-memory chunks
        query_tokens = _tokenize(query)
        scored: list[dict[str, Any]] = []
        for chunk in self._memory_chunks:
            if chunk["organization_id"] != organization_id:
                continue
            if department and chunk.get("department", "").lower() != department.lower():
                continue

            doc_tokens = _tokenize(chunk["content"])
            overlap = len(query_tokens & doc_tokens)
            kw_score = overlap / len(query_tokens) if query_tokens else 0.0
            sem_score = _cosine_similarity(query_embedding, chunk.get("embedding"))

            if query_embedding is not None:
                combined = semantic_weight * sem_score + keyword_weight * kw_score
                passes = combined >= 0.2
            else:
                combined = kw_score
                # Require at least 2 meaningful word matches OR >=34% token overlap
                # so unrelated short queries return empty while multi-intent queries still match.
                passes = overlap >= 2 or kw_score >= 0.34

            if passes and combined > 0:
                item = deepcopy(chunk)
                item["semantic_score"] = round(sem_score, 4)
                item["keyword_score"] = round(kw_score, 4)
                item["combined_score"] = round(combined, 4)
                scored.append(item)

        scored.sort(key=lambda r: r["combined_score"], reverse=True)
        return scored[:top_k]
