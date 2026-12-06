"""Pydantic schemas for evaluation datasets and runs."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class EvaluationQuestionInput(BaseModel):
    question: str = Field(..., min_length=1)
    expected_answer: str = Field(..., min_length=1)
    expected_source: Optional[str] = None
    expected_sources: Optional[List[str]] = None
    expected_pages: Optional[List[int]] = None
    relevant_chunk_ids: Optional[List[str]] = None
    reference_text: Optional[str] = None


class EvaluationQuestionResponse(BaseModel):
    id: str
    dataset_id: str
    question: str
    expected_answer: str
    expected_source: Optional[str] = None
    expected_sources: Optional[List[str]] = None
    expected_pages: Optional[List[int]] = None
    relevant_chunk_ids: Optional[List[str]] = None
    reference_text: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class EvaluationDatasetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    questions: List[EvaluationQuestionInput] = Field(default_factory=list)


class EvaluationDatasetUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    questions: Optional[List[EvaluationQuestionInput]] = None


class EvaluationDatasetResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    question_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EvaluationDatasetDetailResponse(EvaluationDatasetResponse):
    questions: List[EvaluationQuestionResponse]


class EvaluationRunRequest(BaseModel):
    dataset_id: str
    strategy: str = Field(default="hybrid_rerank")
    top_k: int = Field(default=5, ge=1, le=20)
    evaluate_answers: bool = Field(default=True)


class EvaluationResultSchema(BaseModel):
    id: str
    run_id: str
    question_id: str
    question_text: str
    expected_answer: str
    generated_answer: Optional[str] = None
    retrieved_sources: Optional[List[str]] = None
    retrieved_chunk_ids: Optional[List[str]] = None
    citations: Optional[List[Dict[str, Any]]] = None
    recall_at_1: float
    recall_at_3: float
    recall_at_5: float
    precision_at_1: float
    precision_at_3: float
    precision_at_5: float
    reciprocal_rank: float
    answer_correctness: Optional[float] = None
    faithfulness: Optional[float] = None
    retrieval_latency_ms: float
    generation_latency_ms: Optional[float] = None
    passed: bool

    model_config = {"from_attributes": True}


class EvaluationRunResponse(BaseModel):
    id: str
    dataset_id: str
    retrieval_strategy: str
    top_k: int
    evaluate_answers: bool
    status: str
    regression_passed: Optional[bool] = None
    regression_details: Optional[Dict[str, Any]] = None
    recall_at_1: Optional[float] = None
    recall_at_3: Optional[float] = None
    recall_at_5: Optional[float] = None
    precision_at_1: Optional[float] = None
    precision_at_3: Optional[float] = None
    precision_at_5: Optional[float] = None
    mrr: Optional[float] = None
    answer_correctness: Optional[float] = None
    faithfulness: Optional[float] = None
    avg_retrieval_latency_ms: Optional[float] = None
    avg_generation_latency_ms: Optional[float] = None
    total_questions: int
    passed_questions: int
    failed_questions: int
    config_snapshot: Optional[Dict[str, Any]] = None
    model_info: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    execution_time_ms: Optional[float] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
