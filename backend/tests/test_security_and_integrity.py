"""Security, health probe, and storage integrity tests."""

import pymupdf as fitz
import pytest

from app.database.integrity import check_storage_integrity
from app.embeddings.embedder import EmbeddingEngine
from app.ingestion.pipeline import (
    process_document,
    sanitize_filename,
    save_uploaded_document,
    validate_upload_file,
)


def test_security_headers_and_k8s_probes(client):
    live = client.get("/api/v1/health/live")
    assert live.status_code == 200
    assert live.json()["status"] == "alive"
    assert live.headers.get("x-content-type-options") == "nosniff"
    assert live.headers.get("x-frame-options") == "DENY"
    assert live.headers.get("cache-control") == "no-store"

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"


def test_upload_security_validation():
    # Path traversal sanitization
    assert sanitize_filename("../../etc/passwd") == "passwd"
    assert sanitize_filename("..\\..\\evil.pdf") == "evil.pdf"

    # Unsupported extension
    with pytest.raises(ValueError, match="Unsupported file extension"):
        validate_upload_file("malware.exe", "application/octet-stream", b"MZ\x90\x00")

    # Empty file
    with pytest.raises(ValueError, match="empty"):
        validate_upload_file("empty.txt", "text/plain", b"")

    # Spoofed PDF signature
    with pytest.raises(ValueError, match="Invalid PDF signature"):
        validate_upload_file("fake.pdf", "application/pdf", b"not a real pdf binary")

    # Spoofed DOCX signature
    with pytest.raises(ValueError, match="Invalid DOCX signature"):
        validate_upload_file("fake.docx", None, b"not a zip archive")

    # Binary disguised as TXT
    with pytest.raises(ValueError, match="binary null bytes"):
        validate_upload_file("binary.txt", "text/plain", b"hello\x00world")


def test_storage_integrity_checker(test_db_session, test_vector_store, temp_dirs):
    doc_pdf = fitz.open()
    p = doc_pdf.new_page()
    p.insert_text((72, 72), "Integrity test document content.")
    pdf_bytes = doc_pdf.tobytes()
    doc_pdf.close()

    embedder = EmbeddingEngine(use_mock=True)
    doc = save_uploaded_document(
        test_db_session, "integrity.pdf", "application/pdf", pdf_bytes, upload_dir=temp_dirs / "uploads"
    )
    process_document(doc.id, test_db_session, vector_store=test_vector_store, embedding_engine=embedder)

    healthy_report = check_storage_integrity(test_db_session, test_vector_store)
    assert healthy_report["healthy"] is True
    assert healthy_report["summary"]["missing_vectors"] == 0
    assert healthy_report["summary"]["missing_source_files"] == 0

    # Delete source file on disk to verify non-destructive detection
    from pathlib import Path
    Path(doc.file_path).unlink()
    degraded_report = check_storage_integrity(test_db_session, test_vector_store)
    assert degraded_report["healthy"] is False
    assert degraded_report["summary"]["missing_source_files"] == 1
