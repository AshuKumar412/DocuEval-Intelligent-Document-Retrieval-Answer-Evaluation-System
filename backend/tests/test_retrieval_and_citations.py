"""Integration tests for ingestion, 4-strategy retrieval, citations, and deletion."""

import fitz
from app.citations.verifier import assess_evidence_sufficiency, verify_citations
from app.embeddings.embedder import EmbeddingEngine
from app.ingestion.pipeline import delete_document_and_data, process_document, save_uploaded_document
from app.models.db_models import DocumentChunk
from app.retrieval.retriever import VALID_STRATEGIES, retrieve


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_ingestion_retrieval_and_deletion(test_db_session, test_vector_store, temp_dirs):
    pdf_bytes = _make_sample_pdf_bytes(
        "DocuEval HR Policy: Employees receive 20 days of paid annual leave and 16 weeks of parental leave. "
        "Expense reports must be submitted within 30 days of travel."
    )
    embedder = EmbeddingEngine(use_mock=True)

    doc = save_uploaded_document(
        test_db_session,
        filename="hr_policy.pdf",
        content_type="application/pdf",
        content=pdf_bytes,
        upload_dir=temp_dirs / "uploads",
    )
    assert doc.status == "UPLOADED"

    processed = process_document(
        doc.id,
        test_db_session,
        vector_store=test_vector_store,
        embedding_engine=embedder,
    )
    assert processed.status == "COMPLETED"
    assert processed.simple_chunk_count >= 1
    assert processed.semantic_chunk_count >= 1

    # Duplicate detection
    try:
        save_uploaded_document(
            test_db_session,
            filename="hr_policy_copy.pdf",
            content_type="application/pdf",
            content=pdf_bytes,
            upload_dir=temp_dirs / "uploads",
        )
        assert False, "Expected FileExistsError for duplicate document"
    except FileExistsError:
        pass

    # Test all four retrieval strategies
    for strat in VALID_STRATEGIES:
        out = retrieve(
            db=test_db_session,
            query="How many weeks of parental leave do employees receive?",
            strategy=strat,
            top_k=3,
            vector_store=test_vector_store,
            embedding_engine=embedder,
        )
        assert len(out.results) >= 1
        assert "parental leave" in out.results[0].text.lower()

        citations = verify_citations(test_db_session, out.results)
        assert len(citations) >= 1
        assert all(c.verified for c in citations)

    # Insufficient evidence check for unrelated query
    unrelated = retrieve(
        db=test_db_session,
        query="quantum entanglement superconductor lattice constant",
        strategy="simple",
        top_k=3,
        vector_store=test_vector_store,
        embedding_engine=embedder,
    )
    sufficient, msg = assess_evidence_sufficiency(
        "quantum entanglement superconductor lattice constant",
        unrelated.results,
        similarity_threshold=0.5,
    )
    assert sufficient is False
    assert "sufficient evidence" in msg.lower()

    # Deletion must remove SQLite chunks AND ChromaDB vectors
    deleted = delete_document_and_data(doc.id, test_db_session, vector_store=test_vector_store)
    assert deleted is True
    assert test_db_session.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).count() == 0
    stats = test_vector_store.get_stats()
    assert stats["total_vectors"] == 0
