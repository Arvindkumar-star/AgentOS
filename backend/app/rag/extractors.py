"""Document text extraction helpers.

Supports .txt, .md, .csv, .json out of the box using Python stdlib.
Uses optional `pypdf` and `python-docx` when installed for PDF/DOCX uploads.
"""

from __future__ import annotations

import io
from pathlib import Path


def extract_text_from_bytes(filename: str, content: bytes) -> tuple[str | None, str]:
    """Return (extracted_text_or_none, status_note)."""
    ext = Path(filename).suffix.lower()

    if ext in {".txt", ".md", ".csv", ".json"}:
        return content.decode("utf-8", errors="replace"), "extracted_text"

    if ext == ".pdf":
        try:
            from pypdf import PdfReader  # type: ignore[import-not-found]
        except ImportError:
            return None, "install pypdf for automatic PDF text extraction"
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages), "extracted_pdf"

    if ext == ".docx":
        try:
            from docx import Document  # type: ignore[import-not-found]
        except ImportError:
            return None, "install python-docx for automatic DOCX text extraction"
        doc = Document(io.BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs), "extracted_docx"

    return None, f"unsupported_extension:{ext or 'none'}"

