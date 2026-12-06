"""Retrieval playground and strategy comparison endpoints."""

from dataclasses import asdict
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database.session import get_db
from app.models.db_models import Document, User
from app.retrieval.retriever import VALID_STRATEGIES, retrieve
from app.schemas.retrieval import (
    RetrievalCompareRequest,
    RetrievalCompareResponse,
    RetrievalSearchRequest,
    RetrievalSearchResponse,
    RetrievedChunkSchema,
)

router = APIRouter(prefix="/retrieval", tags=["Retrieval"])


def _resolve_user_doc_ids(
    db: Session, user_id: str, requested_ids: Optional[List[str]]
) -> List[str]:
    owned_ids = [
        row[0]
        for row in db.query(Document.id)
        .filter(Document.user_id == user_id, Document.status == "COMPLETED")
        .all()
    ]
    if requested_ids is not None:
        allowed = set(owned_ids)
        return [doc_id for doc_id in requested_ids if doc_id in allowed]
    return owned_ids


@router.post("/search", response_model=RetrievalSearchResponse)
def search_chunks(
    payload: RetrievalSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.strategy not in VALID_STRATEGIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid strategy '{payload.strategy}'. Choose from: {', '.join(VALID_STRATEGIES)}",
        )
    scoped_doc_ids = _resolve_user_doc_ids(db, current_user.id, payload.document_ids)
    if not scoped_doc_ids:
        return RetrievalSearchResponse(
            query=payload.query,
            strategy=payload.strategy,
            top_k=payload.top_k,
            results=[],
            latency_ms=0.0,
            embedding_latency_ms=0.0,
            rerank_latency_ms=0.0,
        )
    out = retrieve(
        db=db,
        query=payload.query,
        strategy=payload.strategy,
        top_k=payload.top_k,
        similarity_threshold=payload.similarity_threshold,
        document_ids=scoped_doc_ids,
    )
    return RetrievalSearchResponse(
        query=out.query,
        strategy=out.strategy,
        top_k=out.top_k,
        results=[RetrievedChunkSchema(**asdict(r)) for r in out.results],
        latency_ms=out.latency_ms,
        embedding_latency_ms=out.embedding_latency_ms,
        rerank_latency_ms=out.rerank_latency_ms,
    )


@router.post("/compare", response_model=RetrievalCompareResponse)
def compare_retrieval_strategies(
    payload: RetrievalCompareRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    scoped_doc_ids = _resolve_user_doc_ids(db, current_user.id, payload.document_ids)
    comparisons = {}
    for strat in payload.strategies:
        if strat not in VALID_STRATEGIES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid strategy '{strat}'. Choose from: {', '.join(VALID_STRATEGIES)}",
            )
        if not scoped_doc_ids:
            comparisons[strat] = RetrievalSearchResponse(
                query=payload.query,
                strategy=strat,
                top_k=payload.top_k,
                results=[],
                latency_ms=0.0,
                embedding_latency_ms=0.0,
                rerank_latency_ms=0.0,
            )
            continue
        out = retrieve(
            db=db,
            query=payload.query,
            strategy=strat,
            top_k=payload.top_k,
            document_ids=scoped_doc_ids,
        )
        comparisons[strat] = RetrievalSearchResponse(
            query=out.query,
            strategy=out.strategy,
            top_k=out.top_k,
            results=[RetrievedChunkSchema(**asdict(r)) for r in out.results],
            latency_ms=out.latency_ms,
            embedding_latency_ms=out.embedding_latency_ms,
            rerank_latency_ms=out.rerank_latency_ms,
        )
    return RetrievalCompareResponse(
        query=payload.query,
        top_k=payload.top_k,
        comparisons=comparisons,
    )
