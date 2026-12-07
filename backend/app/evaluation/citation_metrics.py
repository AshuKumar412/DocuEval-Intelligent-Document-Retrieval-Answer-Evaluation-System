"""Citation verification and evidence sufficiency metrics."""

from __future__ import annotations

from typing import Dict, Sequence

from sqlalchemy.orm import Session

from app.citations.verifier import assess_evidence_sufficiency, verify_citations


def evaluate_citations_for_query(
    db: Session,
    query: str,
    retrieved_chunks: Sequence[object],
    doc_id_to_code: Dict[str, str],
    relevant_doc_ids: Sequence[str],
    relevant_pages: Sequence[int],
    answerable: bool,
    similarity_threshold: float = 0.25,
) -> Dict[str, object]:
    """Evaluate citation verification rate, doc/page match, and sufficiency gating."""
    citations = verify_citations(db, list(retrieved_chunks))
    sufficient, _reason = assess_evidence_sufficiency(
        query=query,
        chunks=list(retrieved_chunks),
        similarity_threshold=similarity_threshold,
    )

    verified_count = sum(1 for c in citations if c.verified)
    total_citations = len(citations)
    verification_rate = round(verified_count / total_citations, 4) if total_citations else 0.0

    rel_docs = set(relevant_doc_ids)
    rel_pages = set(int(p) for p in relevant_pages)

    cited_doc_codes = [doc_id_to_code.get(str(c.document_id), "") for c in citations]
    cited_pages = [int(c.page_number or 0) for c in citations]
    top_score = float(getattr(retrieved_chunks[0], "final_score", 0.0)) if retrieved_chunks else 0.0

    doc_hit = any(code in rel_docs for code in cited_doc_codes) if rel_docs else False
    page_hit = any(
        (code in rel_docs and page in rel_pages)
        for code, page in zip(cited_doc_codes, cited_pages)
    ) if (rel_docs and rel_pages) else False

    return {
        "total_citations": total_citations,
        "verified_citations": verified_count,
        "citation_verification_rate": verification_rate,
        "cited_doc_hit": doc_hit,
        "cited_page_hit": page_hit,
        "evidence_sufficient": bool(sufficient),
        "sufficiency_confidence": round(top_score, 4),
        "correct_unanswerable_gate": (not bool(sufficient)) if not answerable else None,
    }
