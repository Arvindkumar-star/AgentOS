"""Tests for DOCX/PDF extraction, EmbeddingService fallback, and 30-question evaluation harness."""

import asyncio
import io

from docx import Document
from pypdf import PdfWriter

from app.core.config import Settings
from app.evaluation.dataset import EVAL_QUESTIONS
from app.evaluation.harness import run_evaluation
from app.rag.extractors import extract_text_from_bytes
from app.services.embeddings import EmbeddingService


def test_docx_and_pdf_extractors_work_with_real_bytes():
    # Real DOCX bytes in memory
    doc = Document()
    doc.add_paragraph("Maximum local travel reimbursement is INR 5000 per month.")
    buf = io.BytesIO()
    doc.save(buf)
    text, note = extract_text_from_bytes("Expense_Policy.docx", buf.getvalue())
    assert note == "extracted_docx"
    assert text is not None
    assert "5000" in text

    # Real valid PDF bytes in memory
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    pdf_buf = io.BytesIO()
    writer.write(pdf_buf)
    pdf_text, pdf_note = extract_text_from_bytes("blank.pdf", pdf_buf.getvalue())
    assert pdf_note == "extracted_pdf"
    assert pdf_text is not None


def test_embedding_service_graceful_fallback():
    settings = Settings(supabase_url="", supabase_service_role_key="")
    service = EmbeddingService(settings)
    if not service.package_installed:
        assert service.embed_texts(["hello"]) is None
        assert service.embed_query("hello") is None


def test_thirty_question_evaluation_harness_scores():
    assert len(EVAL_QUESTIONS) == 30
    report = asyncio.run(run_evaluation())
    metrics = report["metrics"]

    assert metrics["total_questions"] == 30
    assert metrics["tool_success_rate"] == 1.0
    assert metrics["task_completion_rate"] == 1.0
    assert metrics["retrieval_recall"] >= 0.9
    assert metrics["citation_accuracy"] >= 0.9
    assert metrics["faithfulness"] >= 0.9
    assert metrics["answer_correctness"] >= 0.9
    assert metrics["passed_questions"] >= 27

