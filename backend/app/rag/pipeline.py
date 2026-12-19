"""RAG pipeline for AgentOS backed by Supabase pgvector + hybrid search.

Stage 1 — Ingestion:
  1. Document loading (PDF/DOCX/TXT/CSV)
  2. Text cleaning (extra spaces, control chars, repeated page markers)
  3. Chunking (default: ~650 words/tokens target, ~75 overlap — tunable via eval)
  4. Metadata extraction (organization_id, document_id, filename, department, category, page)
  5. Embeddings (Hugging Face all-MiniLM-L6-v2, 384 dims — optional until installed)
  6. Vector + full-text indexing (Supabase pgvector `document_chunks`)

Stage 2 — Retrieval & Generation:
  1. Query understanding & rewriting
  2. Hybrid search (semantic cosine + keyword FTS) scoped by organization_id
  3. Reranking
  4. Context construction + grounded Groq LLM generation
  5. Citation generation
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ChunkingConfig:
    chunk_size_words: int = 650
    chunk_overlap_words: int = 75


DEFAULT_CHUNKING = ChunkingConfig()


def clean_text(raw_text: str) -> str:
    """Normalize whitespace, line breaks, and common extraction artifacts."""
    if not raw_text:
        return ""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    # Collapse repeated horizontal spaces/tabs
    text = re.sub(r"[ \t]+", " ", text)
    # Remove isolated "Page X" / "Page X of Y" lines
    text = re.sub(r"(?im)^\s*page\s+\d+(?:\s+of\s+\d+)?\s*$", "", text)
    # Collapse 3+ newlines down to paragraph break
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(
    text: str,
    *,
    config: ChunkingConfig = DEFAULT_CHUNKING,
) -> list[str]:
    """Split cleaned text into overlapping chunks preserving boundary context."""
    cleaned = clean_text(text)
    if not cleaned:
        return []

    if config.chunk_overlap_words >= config.chunk_size_words:
        raise ValueError("chunk_overlap_words must be smaller than chunk_size_words.")

    words = cleaned.split()
    if len(words) <= config.chunk_size_words:
        return [" ".join(words)]

    chunks: list[str] = []
    step = config.chunk_size_words - config.chunk_overlap_words
    for start in range(0, len(words), step):
        slice_words = words[start : start + config.chunk_size_words]
        if not slice_words:
            break
        chunks.append(" ".join(slice_words))
        if start + config.chunk_size_words >= len(words):
            break
    return chunks


def build_chunk_records(
    raw_text: str,
    *,
    organization_id: str,
    document_id: str,
    filename: str,
    department: str = "General",
    category: str = "Policy",
    page_number: int | None = None,
    config: ChunkingConfig = DEFAULT_CHUNKING,
) -> list[dict[str, Any]]:
    """Convert raw document text into metadata-rich chunk dicts ready for pgvector."""
    pieces = chunk_text(raw_text, config=config)
    records: list[dict[str, Any]] = []
    for idx, content in enumerate(pieces):
        records.append(
            {
                "organization_id": organization_id,
                "document_id": document_id,
                "chunk_index": idx,
                "content": content,
                "page_number": page_number,
                "department": department,
                "category": category,
                "metadata": {
                    "filename": filename,
                    "chunk_index": idx,
                    "total_chunks": len(pieces),
                    "department": department,
                    "category": category,
                },
                "embedding": None,
            }
        )
    return records


def format_citations(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract clean, deduplicated citation objects from retrieved chunks."""
    seen: set[tuple[str, int | None, str]] = set()
    citations: list[dict[str, Any]] = []
    for chunk in chunks:
        meta = chunk.get("metadata") or {}
        document = meta.get("filename") or chunk.get("document_id", "unknown")
        page = chunk.get("page_number")
        section = chunk.get("category") or chunk.get("department") or ""
        key = (document, page, section)
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            {
                "document": document,
                "page": page,
                "section": section,
                "score": chunk.get("combined_score"),
            }
        )
    return citations


def build_grounded_messages(query: str, chunks: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Construct grounded system + user messages preventing invented company policies."""
    if not chunks:
        context_block = "NO MATCHING COMPANY DOCUMENTS FOUND."
    else:
        parts = []
        for idx, c in enumerate(chunks, start=1):
            meta = c.get("metadata") or {}
            src = meta.get("filename") or c.get("document_id", "unknown")
            page = f", page {c['page_number']}" if c.get("page_number") else ""
            parts.append(f"[Source {idx}: {src}{page}]\n{c['content']}")
        context_block = "\n\n".join(parts)

    system_prompt = (
        "You are the AgentOS Research Agent. Answer strictly using the provided company "
        "document excerpts. Write clear, concise bullet points when answering multiple parts. "
        "Cite sources inline using the actual document filename (and page if shown), for example "
        "(Expense_Policy.pdf) — do NOT use internal labels like 'Source 1' or '【Source 1】'. "
        "If the context does not contain enough evidence, reply exactly: "
        "\"I couldn't find sufficient information in the available company documents.\""
    )
    user_prompt = f"Retrieved Context:\n{context_block}\n\nQuestion:\n{query}"
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
