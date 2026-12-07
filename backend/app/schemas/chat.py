"""Pydantic schemas for AI Assistant chat and citations."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class CitationSchema(BaseModel):
    document_id: str
    document_name: str
    page_number: Optional[int] = None
    page_range: Optional[str] = None
    chunk_id: str
    source_text: str
    retrieval_rank: int
    retrieval_score: float
    verified: bool


class ClaimSupportSchema(BaseModel):
    statement: str
    status: str  # supported | partially_supported | unsupported
    support_score: float


class ChatAskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    session_id: Optional[str] = None
    mode: str = Field(default="document")  # document | general
    strategy: str = Field(default="hybrid_rerank")
    top_k: int = Field(default=5, ge=1, le=20)
    document_ids: Optional[List[str]] = None
    model: Optional[str] = None


class ChatAskResponse(BaseModel):
    session_id: str
    message_id: str
    question: str
    answer: str
    mode: str = "document"
    evidence_sufficient: bool
    citations: List[CitationSchema]
    claim_support: List[ClaimSupportSchema] = Field(default_factory=list)
    retrieval_strategy: str
    retrieval_latency_ms: float
    generation_latency_ms: float
    total_latency_ms: float
    model_used: Optional[str] = None


class ChatMessageSchema(BaseModel):
    id: str
    role: str
    content: str
    retrieval_strategy: Optional[str] = None
    evidence_sufficient: Optional[bool] = None
    citations: Optional[List[CitationSchema]] = None
    latency_ms: Optional[float] = None
    model_used: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionSummary(BaseModel):
    id: str
    title: str
    retrieval_strategy: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionDetail(BaseModel):
    id: str
    title: str
    retrieval_strategy: str
    messages: List[ChatMessageSchema]
    created_at: datetime
    updated_at: datetime
