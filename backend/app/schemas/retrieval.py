"""Pydantic schemas for retrieval playground and debugging."""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class RetrievalSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    strategy: str = Field(default="hybrid_rerank")
    top_k: int = Field(default=5, ge=1, le=50)
    similarity_threshold: Optional[float] = Field(default=None, ge=-1.0, le=1.0)
    document_ids: Optional[List[str]] = None


class RetrievedChunkSchema(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    page_number: Optional[int] = None
    page_range: Optional[str] = None
    chunk_index: int
    chunking_strategy: str
    text: str
    vector_score: Optional[float] = None
    vector_rank: Optional[int] = None
    bm25_score: Optional[float] = None
    bm25_rank: Optional[int] = None
    rrf_score: Optional[float] = None
    rrf_rank: Optional[int] = None
    rerank_score: Optional[float] = None
    rerank_rank: Optional[int] = None
    final_score: float
    final_rank: int


class RetrievalSearchResponse(BaseModel):
    query: str
    strategy: str
    top_k: int
    results: List[RetrievedChunkSchema]
    latency_ms: float
    embedding_latency_ms: float
    rerank_latency_ms: float


class RetrievalCompareRequest(BaseModel):
    query: str = Field(..., min_length=1)
    strategies: List[str] = Field(default=["simple", "semantic", "hybrid", "hybrid_rerank"])
    top_k: int = Field(default=5, ge=1, le=20)
    document_ids: Optional[List[str]] = None


class RetrievalCompareResponse(BaseModel):
    query: str
    top_k: int
    comparisons: Dict[str, RetrievalSearchResponse]
