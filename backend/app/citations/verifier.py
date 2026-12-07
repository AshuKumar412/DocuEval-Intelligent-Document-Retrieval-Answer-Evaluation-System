"""Citation generation, verification, and evidence sufficiency checks."""

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.db_models import Document, DocumentChunk
from app.retrieval.retriever import RetrievedChunk

INSUFFICIENT_EVIDENCE_MESSAGE = (
    "I could not find sufficient evidence in the available documents to answer this question."
)


@dataclass
class VerifiedCitation:
    document_id: str
    document_name: str
    page_number: Optional[int]
    page_range: Optional[str]
    chunk_id: str
    source_text: str
    retrieval_rank: int
    retrieval_score: float
    verified: bool


def assess_evidence_sufficiency(
    query: str,
    chunks: List[RetrievedChunk],
    similarity_threshold: float = 0.25,
) -> Tuple[bool, Optional[str]]:
    """
    Determine whether retrieved chunks provide sufficient evidence to attempt a grounded answer.
    Does not equate a single raw vector similarity score with full confidence.
    """
    if not chunks:
        return False, INSUFFICIENT_EVIDENCE_MESSAGE

    q_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
    # Ignore very short stop words for overlap check
    meaningful_q = {t for t in q_tokens if len(t) > 2}

    has_relevant_signal = False
    for c in chunks:
        strong_semantic = c.vector_score is not None and c.vector_score >= max(similarity_threshold, 0.35)
        strong_rerank = c.rerank_score is not None and c.rerank_score >= 0.0
        vec_ok = c.vector_score is not None and c.vector_score >= similarity_threshold
        bm25_ok = c.bm25_score is not None and c.bm25_score > 0.0
        rerank_ok = c.rerank_score is not None and c.rerank_score > -2.0
        c_tokens = set(re.findall(r"[a-z0-9]+", c.text.lower()))
        lexical_overlap = len(meaningful_q & c_tokens) > 0 if meaningful_q else True

        if strong_semantic or strong_rerank or ((vec_ok or bm25_ok or rerank_ok) and lexical_overlap):
            has_relevant_signal = True
            break

    if not has_relevant_signal:
        return False, INSUFFICIENT_EVIDENCE_MESSAGE

    return True, None


def verify_citations(
    db: Session,
    retrieved_chunks: List[RetrievedChunk],
) -> List[VerifiedCitation]:
    """
    Verify each retrieved chunk against SQLite Document and DocumentChunk records.
    Never invents citations from LLM output.
    """
    if not retrieved_chunks:
        return []

    doc_ids = list({c.document_id for c in retrieved_chunks if c.document_id})
    chunk_ids = list({c.chunk_id for c in retrieved_chunks if c.chunk_id})

    existing_docs = {
        d.id: d for d in db.query(Document).filter(Document.id.in_(doc_ids)).all()
    }
    existing_chunks = {
        ch.id: ch for ch in db.query(DocumentChunk).filter(DocumentChunk.id.in_(chunk_ids)).all()
    }

    citations: List[VerifiedCitation] = []
    for chunk in retrieved_chunks:
        db_doc = existing_docs.get(chunk.document_id)
        db_chunk = existing_chunks.get(chunk.chunk_id)

        is_verified = (
            db_doc is not None
            and db_doc.status == "COMPLETED"
            and db_chunk is not None
            and db_chunk.document_id == db_doc.id
            and db_chunk.text == chunk.text
            and db_chunk.page_number == chunk.page_number
        )

        citations.append(
            VerifiedCitation(
                document_id=chunk.document_id,
                document_name=db_doc.original_filename if db_doc else chunk.document_name,
                page_number=chunk.page_number,
                page_range=chunk.page_range,
                chunk_id=chunk.chunk_id,
                source_text=chunk.text,
                retrieval_rank=chunk.final_rank,
                retrieval_score=round(float(chunk.final_score), 4),
                verified=is_verified,
            )
        )

    return citations


@dataclass
class ClaimSupportItem:
    statement: str
    status: str  # supported | partially_supported | unsupported
    support_score: float


def classify_answer_claims(
    answer_text: str,
    citations: List[VerifiedCitation],
) -> List[ClaimSupportItem]:
    """
    Classify each sentence in the generated answer as supported, partially_supported,
    or unsupported based on verified citation source texts.
    """
    if not answer_text or not answer_text.strip():
        return []

    verified_texts = [c.source_text for c in citations if c.verified]
    sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+|\n+", answer_text.strip())
        if len(s.strip()) > 8
    ]
    if not sentences:
        sentences = [answer_text.strip()]

    items: List[ClaimSupportItem] = []
    for sent in sentences:
        if not verified_texts:
            items.append(ClaimSupportItem(statement=sent, status="unsupported", support_score=0.0))
            continue

        s_tokens = {t for t in re.findall(r"[a-z0-9]+", sent.lower()) if len(t) > 2}
        if not s_tokens:
            items.append(ClaimSupportItem(statement=sent, status="supported", support_score=1.0))
            continue

        best_overlap = 0.0
        for txt in verified_texts:
            c_tokens = set(re.findall(r"[a-z0-9]+", txt.lower()))
            overlap = len(s_tokens & c_tokens) / len(s_tokens)
            if overlap > best_overlap:
                best_overlap = overlap

        if best_overlap >= 0.55:
            st = "supported"
        elif best_overlap >= 0.25:
            st = "partially_supported"
        else:
            st = "unsupported"

        items.append(
            ClaimSupportItem(
                statement=sent,
                status=st,
                support_score=round(best_overlap, 3),
            )
        )

    return items
