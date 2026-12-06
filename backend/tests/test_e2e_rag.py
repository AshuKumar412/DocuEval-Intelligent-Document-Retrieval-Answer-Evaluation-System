"""End-to-end RAG validation across query types, all 4 strategies, and citation claim support."""

import pymupdf as fitz

from app.citations.verifier import (
    assess_evidence_sufficiency,
    classify_answer_claims,
    verify_citations,
)
from app.embeddings.embedder import EmbeddingEngine
from app.ingestion.pipeline import delete_document_and_data, process_document, save_uploaded_document
from app.models.db_models import DocumentChunk
from app.retrieval.retriever import retrieve


def _build_pdf(pages_text: list[str]) -> bytes:
    doc = fitz.open()
    for txt in pages_text:
        p = doc.new_page()
        p.insert_text((72, 72), txt)
    b = doc.tobytes()
    doc.close()
    return b


def test_e2e_rag_query_matrix_and_four_strategies(test_db_session, test_vector_store, temp_dirs):
    embedder = EmbeddingEngine(use_mock=True)

    pdf1 = _build_pdf([
        "Section 1: Effective January 15, 2026, the cloud infrastructure SLA guarantees 99.95% uptime. "
        "Kubernetes PodDisruptionBudget must be configured for production deployments.",
        "Section 2: Travel reimbursement limit for international flights is 1800 USD. "
        "Receipts must be submitted within 30 days.",
    ])
    pdf2 = _build_pdf([
        "Addendum 2026: For executive travel, international flight reimbursement limit is 2500 USD. "
        "Standard employees remain at 1800 USD.",
    ])

    d1 = save_uploaded_document(
        test_db_session, "ops_handbook.pdf", "application/pdf", pdf1, upload_dir=temp_dirs / "uploads"
    )
    d2 = save_uploaded_document(
        test_db_session, "travel_addendum.pdf", "application/pdf", pdf2, upload_dir=temp_dirs / "uploads"
    )
    process_document(d1.id, test_db_session, vector_store=test_vector_store, embedding_engine=embedder)
    process_document(d2.id, test_db_session, vector_store=test_vector_store, embedding_engine=embedder)

    # 1. Simple strategy
    r_simple = retrieve(
        test_db_session, "What is the cloud infrastructure SLA uptime?",
        strategy="simple", top_k=3, vector_store=test_vector_store, embedding_engine=embedder,
    )
    assert r_simple.results[0].vector_score is not None
    assert r_simple.results[0].page_number == 1

    # 2. Semantic strategy
    r_sem = retrieve(
        test_db_session, "Kubernetes PodDisruptionBudget production",
        strategy="semantic", top_k=3, vector_store=test_vector_store, embedding_engine=embedder,
    )
    assert r_sem.results[0].chunking_strategy == "semantic"

    # 3. Hybrid strategy (must have RRF + BM25)
    r_hyb = retrieve(
        test_db_session, "January 15, 2026 99.95% uptime",
        strategy="hybrid", top_k=3, vector_store=test_vector_store, embedding_engine=embedder,
    )
    assert r_hyb.results[0].rrf_score is not None
    assert r_hyb.results[0].bm25_score is not None

    # 4. Hybrid + Rerank strategy (must have rerank_score)
    r_rr = retrieve(
        test_db_session, "international flight reimbursement limit",
        strategy="hybrid_rerank", top_k=4, vector_store=test_vector_store, embedding_engine=embedder,
    )
    assert r_rr.results[0].rerank_score is not None
    assert r_rr.results[0].rerank_rank == 1

    # Citation verification & claim support classification
    citations = verify_citations(test_db_session, r_rr.results)
    assert all(c.verified for c in citations)

    claims = classify_answer_claims(
        "Standard employees have an international flight reimbursement limit of 1800 USD. "
        "Mars colony shuttle tickets are fully subsidized.",
        citations,
    )
    assert len(claims) == 2
    assert claims[0].status in ("supported", "partially_supported")
    assert claims[1].status == "unsupported"

    # Unrelated query refusal
    r_unrel = retrieve(
        test_db_session, "photosynthesis chlorophyll thylakoid membrane",
        strategy="simple", top_k=3, vector_store=test_vector_store, embedding_engine=embedder,
    )
    ok, _ = assess_evidence_sufficiency(
        "photosynthesis chlorophyll thylakoid membrane",
        r_unrel.results,
        similarity_threshold=0.5,
    )
    assert ok is False

    # Cleanup verification
    delete_document_and_data(d1.id, test_db_session, vector_store=test_vector_store)
    delete_document_and_data(d2.id, test_db_session, vector_store=test_vector_store)
    assert test_db_session.query(DocumentChunk).count() == 0
    assert test_vector_store.get_stats()["total_vectors"] == 0
