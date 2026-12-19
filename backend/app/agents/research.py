"""Research Agent — grounded RAG retrieval over tenant-isolated pgvector chunks."""

from __future__ import annotations

from typing import Any

from app.rag.pipeline import build_grounded_messages, format_citations
from app.services.llm import GroqLLMService
from app.services.vector_store import VectorStoreService

NO_EVIDENCE_MESSAGE = (
    "I couldn't find sufficient information in the available company documents."
)


class ResearchAgent:
    name = "research"

    def __init__(self, vector_store: VectorStoreService, llm: GroqLLMService | None = None) -> None:
        self.vector_store = vector_store
        self.llm = llm

    async def run(
        self,
        *,
        organization_id: str,
        query: str,
        department: str | None = None,
        top_k: int = 5,
    ) -> dict[str, Any]:
        chunks = self.vector_store.search(
            organization_id=organization_id,
            query=query,
            top_k=top_k,
            department=department,
        )
        citations = format_citations(chunks)

        if not chunks:
            return {
                "agent": self.name,
                "grounded": False,
                "answer": NO_EVIDENCE_MESSAGE,
                "citations": [],
                "retrieved_chunks": 0,
                "llm_used": False,
                "excerpts": [],
            }

        excerpts = [
            {
                "document": (c.get("metadata") or {}).get("filename") or c.get("document_id"),
                "page": c.get("page_number"),
                "content": c["content"][:400],
                "score": c.get("combined_score"),
            }
            for c in chunks
        ]

        # Use Groq LLM when GROQ_API_KEY is configured; otherwise deterministic grounded summary.
        if self.llm and self.llm.configured:
            try:
                messages = build_grounded_messages(query, chunks)
                llm_resp = await self.llm.chat(messages)
                return {
                    "agent": self.name,
                    "grounded": True,
                    "answer": llm_resp["content"],
                    "citations": citations,
                    "retrieved_chunks": len(chunks),
                    "llm_used": True,
                    "model": llm_resp["model"],
                    "excerpts": excerpts,
                }
            except Exception as exc:  # pragma: no cover - network fallback
                fallback_note = f" (Groq unavailable: {exc})"
        else:
            fallback_note = ""

        top = chunks[0]
        src = (top.get("metadata") or {}).get("filename") or top.get("document_id", "document")
        page_label = f", page {top['page_number']}" if top.get("page_number") else ""
        answer = (
            f"According to {src}{page_label}: {top['content'][:350]}"
            f"{fallback_note}"
        )
        return {
            "agent": self.name,
            "grounded": True,
            "answer": answer,
            "citations": citations,
            "retrieved_chunks": len(chunks),
            "llm_used": False,
            "excerpts": excerpts,
        }

