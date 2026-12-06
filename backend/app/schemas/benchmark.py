"""Pydantic schemas for Benchmark Lab."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class BenchmarkRunRequest(BaseModel):
    dataset_id: str
    strategies: List[str] = Field(default=["simple", "semantic", "hybrid", "hybrid_rerank"])
    top_k: int = Field(default=5, ge=1, le=20)
    evaluate_answers: bool = Field(default=True)


class BenchmarkResultSchema(BaseModel):
    id: str
    benchmark_run_id: str
    evaluation_run_id: Optional[str] = None
    strategy: str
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
    regression_passed: Optional[bool] = None

    model_config = {"from_attributes": True}


class BenchmarkRunResponse(BaseModel):
    id: str
    dataset_id: str
    strategies: List[str]
    top_k: int
    evaluate_answers: bool
    status: str
    config_snapshot: Optional[Dict[str, Any]] = None
    hardware_info: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    execution_time_ms: Optional[float] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    results: List[BenchmarkResultSchema] = Field(default_factory=list)
    best_per_metric: Dict[str, Optional[str]] = Field(default_factory=dict)

    model_config = {"from_attributes": True}
