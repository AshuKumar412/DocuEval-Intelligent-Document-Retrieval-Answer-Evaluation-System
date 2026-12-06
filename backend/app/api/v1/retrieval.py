"""Retrieval playground and strategy comparison endpoints."""

from dataclasses import asdict
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.retrieval.retriever import VALID_STRATEGIES, retrieve
from app.schemas.retrieval import (
    RetrievalCompareRequest,
    RetrievalCompareResponse,
    RetrievalSearchRequest,
    RetrievalSearchResponse,
    RetrievedChunkSchema,
)

router = APIRouter(prefix="/retrieval", tags=["Retrieval"])


@router.post("/search", response_model=RetrievalSearchResponse)
def search_chunks(payload: RetrievalSearchRequest, db: Session = Depends(get_db)):
    if payload.strategy not in VALID_STRATEGIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid strategy '{payload.strategy}'. Choose from: {', '.join(VALID_STRATEGIES)}",
        )
    out = retrieve(
        db=db,
        query=payload.query,
        strategy=payload.strategy,
        top_k=payload.top_k,
        similarity_threshold=payload.similarity_threshold,
        document_ids=payload.document_ids,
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
def compare_retrieval_strategies(payload: RetrievalCompareRequest, db: Session = Depends(get_db)):
    comparisons = {}
    for strat in payload.strategies:
        if strat not in VALID_STRATEGIES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid strategy '{strat}'. Choose from: {', '.join(VALID_STRATEGIES)}",
            )
        out = retrieve(
            db=db,
            query=payload.query,
            strategy=strat,
            top_k=payload.top_k,
            document_ids=payload.document_ids,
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
