"""Unit tests for document extraction and chunking."""

import fitz
from docx import Document as DocxDocument
import pytest

from app.chunking.chunker import semantic_chunk_pages, simple_chunk_pages
from app.embeddings.embedder import EmbeddingEngine
from app.extraction.extractor import extract_docx, extract_pdf, extract_txt


def test_pdf_extraction_and_page_numbers(temp_dirs):
    pdf_path = temp_dirs / "sample.pdf"
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((72, 72), "Parental leave policy provides 16 weeks of paid leave for primary caregivers.")
    p2 = doc.new_page()
    p2.insert_text((72, 72), "Remote work stipend is 500 dollars per year for home office equipment.")
    doc.save(str(pdf_path))
    doc.close()

    res = extract_pdf(pdf_path)
    assert res.page_count == 2
    assert len(res.pages) == 2
    assert res.pages[0].page_number == 1
    assert "Parental leave" in res.pages[0].text
    assert res.pages[1].page_number == 2
    assert "Remote work stipend" in res.pages[1].text


def test_scanned_empty_pdf_rejected(temp_dirs):
    pdf_path = temp_dirs / "empty_scanned.pdf"
    doc = fitz.open()
    doc.new_page()  # blank page, no text
    doc.save(str(pdf_path))
    doc.close()

    with pytest.raises(ValueError, match="scanned"):
        extract_pdf(pdf_path)


def test_docx_extraction_paragraphs_and_tables(temp_dirs):
    docx_path = temp_dirs / "policy.docx"
    doc = DocxDocument()
    doc.add_paragraph("Annual security training is mandatory for all employees.")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Role"
    table.rows[0].cells[1].text = "Deadline"
    doc.save(str(docx_path))

    res = extract_docx(docx_path)
    assert res.page_count is None
    assert "Annual security training" in res.pages[0].text
    assert "Role | Deadline" in res.pages[0].text


def test_txt_extraction_encoding(temp_dirs):
    txt_path = temp_dirs / "notes.txt"
    txt_path.write_text("DocuEval supports UTF-8 text documents.\nSecond paragraph.", encoding="utf-8")

    res = extract_txt(txt_path)
    assert len(res.pages) == 1
    assert "UTF-8 text documents" in res.pages[0].text


def test_simple_and_semantic_chunking(temp_dirs):
    pdf_path = temp_dirs / "chunk_test.pdf"
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text(
        (72, 72),
        "Sentence one about vacation policy. Sentence two about vacation days. "
        "Sentence three about health insurance benefits. Sentence four about dental coverage.",
    )
    doc.save(str(pdf_path))
    doc.close()

    ext = extract_pdf(pdf_path)
    simple = simple_chunk_pages(
        ext.pages,
        document_id="doc-1",
        document_name="chunk_test.pdf",
        file_hash="abc123",
        chunk_size=80,
        overlap=20,
    )
    assert len(simple) >= 2
    assert all(c.chunking_strategy == "simple" for c in simple)
    assert all(c.page_number == 1 for c in simple)

    embedder = EmbeddingEngine(use_mock=True)
    semantic = semantic_chunk_pages(
        ext.pages,
        document_id="doc-1",
        document_name="chunk_test.pdf",
        file_hash="abc123",
        embed_fn=embedder.embed_texts,
        similarity_threshold=0.75,
        max_chunk_size=200,
    )
    assert len(semantic) >= 1
    assert all(c.chunking_strategy == "semantic" for c in semantic)
