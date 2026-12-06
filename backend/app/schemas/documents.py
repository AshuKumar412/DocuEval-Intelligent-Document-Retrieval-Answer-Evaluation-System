"""Pydantic schemas for document management."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_type: str
    mime_type: Optional[str] = None
    file_size: int
    file_hash: str
    page_count: Optional[int] = None
    chunk_count: int
    simple_chunk_count: int
    semantic_chunk_count: int
    status: str
    error_message: Optional[str] = None
    doc_metadata: Optional[Dict[str, Any]] = None
    uploaded_at: datetime
    processed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int


class DocumentStatusResponse(BaseModel):
    id: str
    status: str
    chunk_count: int
    simple_chunk_count: int
    semantic_chunk_count: int
    error_message: Optional[str] = None
    processed_at: Optional[datetime] = None


class DocumentPreviewChunk(BaseModel):
    id: str
    chunk_index: int
    chunking_strategy: str
    page_number: Optional[int] = None
    page_range: Optional[str] = None
    text: str
    char_count: int


class DocumentPreviewResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    page_count: Optional[int] = None
    status: str
    chunks: List[DocumentPreviewChunk]
    total_chunks: int


class BatchUploadItemResult(BaseModel):
    filename: str
    status: str  # accepted | duplicate | error
    document_id: Optional[str] = None
    message: str


class BatchUploadResponse(BaseModel):
    results: List[BatchUploadItemResult]
    accepted_count: int
    failed_count: int
