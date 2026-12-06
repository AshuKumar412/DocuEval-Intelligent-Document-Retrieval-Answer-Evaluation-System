"""Benchmark engine comparing multiple retrieval strategies on the same dataset."""

import os
import platform
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import logger
from app.evaluation.runner import run_evaluation
from app.models.db_models import BenchmarkResult, BenchmarkRun, EvaluationDataset
from app.monitoring.events import record_event
from app.retrieval.retriever import VALID_STRATEGIES


def get_hardware_info() -> Dict[str, Any]:
    return {
        "os": platform.platform(),
        "processor": platform.processor() or "unknown",
        "cpu_count": os.cpu_count(),
        "python_version": platform.python_version(),
    }


def compute_best_per_metric(results: List[BenchmarkResult]) -> Dict[str, Optional[str]]:
    """Identify the best strategy separately for each metric (no arbitrary overall winner)."""
    if not results:
        return {}

    higher_is_better = [
        "recall_at_1",
        "recall_at_3",
        "recall_at_5",
        "precision_at_1",
        "precision_at_3",
        "precision_at_5",
        "mrr",
        "answer_correctness",
        "faithfulness",
    ]
    lower_is_better = ["avg_retrieval_latency_ms", "avg_generation_latency_ms"]

    best: Dict[str, Optional[str]] = {}
    for metric in higher_is_better:
        valid = [r for r in results if getattr(r, metric) is not None]
        if valid:
            winner = max(valid, key=lambda r: getattr(r, metric))
            best[metric] = winner.strategy

    for metric in lower_is_better:
        valid = [r for r in results if getattr(r, metric) is not None]
        if valid:
            winner = min(valid, key=lambda r: getattr(r, metric))
            best[metric] = winner.strategy

    return best


def run_benchmark(
    db: Session,
    dataset_id: str,
    strategies: Optional[List[str]] = None,
    top_k: int = 5,
    evaluate_answers: bool = True,
    user_id: Optional[str] = None,
) -> BenchmarkRun:
    target_strategies = strategies or list(VALID_STRATEGIES)
    for s in target_strategies:
        if s not in VALID_STRATEGIES:
            raise ValueError(f"Invalid strategy '{s}'. Must be one of {VALID_STRATEGIES}.")

    dataset = db.query(EvaluationDataset).filter(EvaluationDataset.id == dataset_id).first()
    if not dataset:
        raise ValueError(f"Evaluation dataset '{dataset_id}' not found.")

    settings = get_settings()
    bm_run = BenchmarkRun(
        user_id=user_id,
        dataset_id=dataset.id,
        strategies=target_strategies,
        top_k=top_k,
        evaluate_answers=evaluate_answers,
        status="RUNNING",
        config_snapshot={
            "chunk_size": settings.DEFAULT_CHUNK_SIZE,
            "chunk_overlap": settings.DEFAULT_CHUNK_OVERLAP,
            "rrf_k": settings.RRF_K,
            "embedding_model": settings.EMBEDDING_MODEL,
            "reranker_model": settings.RERANKER_MODEL,
            "llm_model": settings.OLLAMA_MODEL if evaluate_answers else None,
        },
        hardware_info=get_hardware_info(),
    )
    db.add(bm_run)
    db.commit()
    db.refresh(bm_run)

    t0 = time.perf_counter()
    try:
        for strat in target_strategies:
            eval_run = run_evaluation(
                db=db,
                dataset_id=dataset_id,
                strategy=strat,
                top_k=top_k,
                evaluate_answers=evaluate_answers,
                user_id=user_id,
            )
            bm_res = BenchmarkResult(
                benchmark_run_id=bm_run.id,
                evaluation_run_id=eval_run.id,
                strategy=strat,
                recall_at_1=eval_run.recall_at_1,
                recall_at_3=eval_run.recall_at_3,
                recall_at_5=eval_run.recall_at_5,
                precision_at_1=eval_run.precision_at_1,
                precision_at_3=eval_run.precision_at_3,
                precision_at_5=eval_run.precision_at_5,
                mrr=eval_run.mrr,
                answer_correctness=eval_run.answer_correctness,
                faithfulness=eval_run.faithfulness,
                avg_retrieval_latency_ms=eval_run.avg_retrieval_latency_ms,
                avg_generation_latency_ms=eval_run.avg_generation_latency_ms,
                regression_passed=eval_run.regression_passed,
            )
            db.add(bm_res)
            db.commit()

        bm_run.status = "COMPLETED"
        bm_run.execution_time_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        bm_run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(bm_run)

        record_event(
            db,
            "INFO",
            "benchmark",
            f"Benchmark run {bm_run.id} completed across {len(target_strategies)} strategies",
            {"benchmark_run_id": bm_run.id},
        )
        return bm_run

    except Exception as exc:
        logger.error("Benchmark run %s failed: %s", bm_run.id, exc)
        bm_run.status = "FAILED"
        bm_run.error_message = str(exc)
        bm_run.execution_time_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        db.commit()
        db.refresh(bm_run)
        raise
