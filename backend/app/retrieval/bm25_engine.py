"""BM25 keyword retrieval engine using rank-bm25."""

import re
from dataclasses import dataclass
from typing import Dict, List, Optional
from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session

from app.models.db_models import DocumentChunk


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


@dataclass
class BM25Hit:
    chunk_id: str
    document_id: str
    document_name: str
    page_number: Optional[int]
    page_range: Optional[str]
    chunk_index: int
    chunking_strategy: str
    text: str
    score: float
    rank: int


def search_bm25(
    db: Session,
    query: str,
    strategy: str = "simple",
    top_k: int = 10,
    document_ids: Optional[List[str]] = None,
) -> List[BM25Hit]:
    """Run BM25 keyword search over persisted chunks in SQLite."""
    q = db.query(DocumentChunk).filter(DocumentChunk.chunking_strategy == strategy)
    if document_ids:
        q = q.filter(DocumentChunk.document_id.in_(document_ids))

    chunks: List[DocumentChunk] = q.all()
    if not chunks:
        return []

    corpus_tokens = [tokenize(c.text) for c in chunks]
    query_tokens = tokenize(query)
    if not query_tokens:
        return []

    bm25 = BM25Okapi(corpus_tokens)
    scores = bm25.get_scores(query_tokens)

    scored_indices = sorted(
        range(len(chunks)),
        key=lambda i: float(scores[i]),
        reverse=True,
    )

    hits: List[BM25Hit] = []
    for rank_idx, i in enumerate(scored_indices[:top_k], start=1):
        c = chunks[i]
        hits.append(
            BM25Hit(
                chunk_id=c.id,
                document_id=c.document_id,
                document_name=c.document_name,
                page_number=c.page_number,
                page_range=c.page_range,
                chunk_index=c.chunk_index,
                chunking_strategy=c.chunking_strategy,
                text=c.text,
                score=float(scores[i]),
                rank=rank_idx,
            )
        )
    return hits
