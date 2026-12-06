"""Application settings endpoints."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.db_models import ApplicationSetting, User
from app.retrieval.retriever import VALID_STRATEGIES

router = APIRouter(prefix="/settings", tags=["Settings"])


class SettingsPayload(BaseModel):
    ollama_model: Optional[str] = None
    embedding_model: Optional[str] = None
    reranker_model: Optional[str] = None
    default_retrieval_strategy: Optional[str] = None
    default_top_k: Optional[int] = Field(default=None, ge=1, le=50)
    default_chunk_size: Optional[int] = Field(default=None, ge=100, le=5000)
    default_chunk_overlap: Optional[int] = Field(default=None, ge=0, le=1000)
    similarity_threshold: Optional[float] = Field(default=None, ge=-1.0, le=1.0)
    vector_weight: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    bm25_weight: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    rrf_k: Optional[int] = Field(default=None, ge=1, le=200)
    min_recall_at_5: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    min_mrr: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    min_faithfulness: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    ollama_temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    ollama_max_tokens: Optional[int] = Field(default=None, ge=64, le=8192)


def _current_settings_dict() -> dict:
    s = get_settings()
    return {
        "ollama_model": s.OLLAMA_MODEL,
        "embedding_model": s.EMBEDDING_MODEL,
        "reranker_model": s.RERANKER_MODEL,
        "default_retrieval_strategy": s.DEFAULT_RETRIEVAL_STRATEGY,
        "default_top_k": s.DEFAULT_TOP_K,
        "default_chunk_size": s.DEFAULT_CHUNK_SIZE,
        "default_chunk_overlap": s.DEFAULT_CHUNK_OVERLAP,
        "similarity_threshold": s.SIMILARITY_THRESHOLD,
        "vector_weight": s.VECTOR_WEIGHT,
        "bm25_weight": s.BM25_WEIGHT,
        "rrf_k": s.RRF_K,
        "min_recall_at_5": s.MIN_RECALL_AT_5,
        "min_mrr": s.MIN_MRR,
        "min_faithfulness": s.MIN_FAITHFULNESS,
        "ollama_temperature": s.OLLAMA_TEMPERATURE,
        "ollama_max_tokens": s.OLLAMA_MAX_TOKENS,
    }


@router.get("")
def get_app_settings(current_user: User = Depends(get_current_user)):
    return _current_settings_dict()


@router.put("")
def update_app_settings(
    payload: SettingsPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    s = get_settings()
    updates = payload.model_dump(exclude_none=True)

    if "default_retrieval_strategy" in updates and updates["default_retrieval_strategy"] not in VALID_STRATEGIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid retrieval strategy. Choose from: {', '.join(VALID_STRATEGIES)}",
        )

    new_chunk_size = updates.get("default_chunk_size", s.DEFAULT_CHUNK_SIZE)
    new_overlap = updates.get("default_chunk_overlap", s.DEFAULT_CHUNK_OVERLAP)
    if new_overlap >= new_chunk_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="chunk_overlap must be strictly less than chunk_size.",
        )

    field_map = {
        "ollama_model": "OLLAMA_MODEL",
        "embedding_model": "EMBEDDING_MODEL",
        "reranker_model": "RERANKER_MODEL",
        "default_retrieval_strategy": "DEFAULT_RETRIEVAL_STRATEGY",
        "default_top_k": "DEFAULT_TOP_K",
        "default_chunk_size": "DEFAULT_CHUNK_SIZE",
        "default_chunk_overlap": "DEFAULT_CHUNK_OVERLAP",
        "similarity_threshold": "SIMILARITY_THRESHOLD",
        "vector_weight": "VECTOR_WEIGHT",
        "bm25_weight": "BM25_WEIGHT",
        "rrf_k": "RRF_K",
        "min_recall_at_5": "MIN_RECALL_AT_5",
        "min_mrr": "MIN_MRR",
        "min_faithfulness": "MIN_FAITHFULNESS",
        "ollama_temperature": "OLLAMA_TEMPERATURE",
        "ollama_max_tokens": "OLLAMA_MAX_TOKENS",
    }

    for k, v in updates.items():
        setattr(s, field_map[k], v)
        row = db.query(ApplicationSetting).filter(ApplicationSetting.key == k).first()
        if row:
            row.value = v
        else:
            db.add(ApplicationSetting(key=k, value=v))

    db.commit()
    return _current_settings_dict()
