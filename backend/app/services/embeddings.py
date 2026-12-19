"""Hugging Face embedding service (`sentence-transformers/all-MiniLM-L6-v2`, 384 dims).

Lazy-loads `sentence-transformers` only if installed so the backend stays fast
and lightweight in environments without PyTorch. Falls back cleanly to None so
Supabase full-text keyword search keeps working without errors.
"""

from __future__ import annotations

from typing import Any

from app.core.config import Settings


class EmbeddingService:
    def __init__(self, settings: Settings) -> None:
        self.model_name = settings.embedding_model
        self.dimensions = settings.embedding_dimensions
        self._model: Any = None
        self._load_attempted = False

    @property
    def package_installed(self) -> bool:
        try:
            import sentence_transformers  # noqa: F401

            return True
        except ImportError:
            return False

    def _ensure_model(self) -> Any:
        if self._load_attempted:
            return self._model
        self._load_attempted = True
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]

            self._model = SentenceTransformer(self.model_name)
        except Exception:
            self._model = None
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]] | None:
        """Return normalized 384-dim float vectors, or None if unavailable."""
        if not texts:
            return []
        model = self._ensure_model()
        if model is None:
            return None
        vectors = model.encode(texts, normalize_embeddings=True)
        return [vec.tolist() for vec in vectors]

    def embed_query(self, query: str) -> list[float] | None:
        result = self.embed_texts([query])
        return result[0] if result else None

