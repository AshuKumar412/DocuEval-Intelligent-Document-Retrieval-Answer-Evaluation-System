"""Benchmark Lab API endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.benchmark.runner import compute_best_per_metric, run_benchmark
from app.core.auth import get_current_user
from app.database.session import get_db
from app.llm.ollama_client import ModelNotInstalledError, OllamaTimeoutError, OllamaUnavailableError
from app.models.db_models import BenchmarkResult, BenchmarkRun, EvaluationDataset, User
from app.schemas.benchmark import BenchmarkResultSchema, BenchmarkRunRequest, BenchmarkRunResponse

router = APIRouter(prefix="/benchmark", tags=["Benchmark"])


def _serialize_benchmark_run(db: Session, run: BenchmarkRun) -> BenchmarkRunResponse:
    results = (
        db.query(BenchmarkResult)
        .filter(BenchmarkResult.benchmark_run_id == run.id)
        .all()
    )
    return BenchmarkRunResponse(
        id=run.id,
        dataset_id=run.dataset_id,
        strategies=run.strategies,
        top_k=run.top_k,
        evaluate_answers=run.evaluate_answers,
        status=run.status,
        config_snapshot=run.config_snapshot,
        hardware_info=run.hardware_info,
        error_message=run.error_message,
        execution_time_ms=run.execution_time_ms,
        created_at=run.created_at,
        completed_at=run.completed_at,
        results=[BenchmarkResultSchema.model_validate(r) for r in results],
        best_per_metric=compute_best_per_metric(results),
    )


@router.post("/run", response_model=BenchmarkRunResponse)
def trigger_benchmark(
    payload: BenchmarkRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = (
        db.query(EvaluationDataset)
        .filter(EvaluationDataset.id == payload.dataset_id, EvaluationDataset.user_id == current_user.id)
        .first()
    )
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    try:
        run = run_benchmark(
            db=db,
            dataset_id=payload.dataset_id,
            strategies=payload.strategies,
            top_k=payload.top_k,
            evaluate_answers=payload.evaluate_answers,
            user_id=current_user.id,
        )
        return _serialize_benchmark_run(db, run)
    except OllamaUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except ModelNotInstalledError as exc:
        raise HTTPException(status_code=status.HTTP_424_FAILED_DEPENDENCY, detail=str(exc))
    except OllamaTimeoutError as exc:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/results", response_model=List[BenchmarkRunResponse])
def list_benchmark_results(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    runs = (
        db.query(BenchmarkRun)
        .filter(BenchmarkRun.user_id == current_user.id)
        .order_by(BenchmarkRun.created_at.desc())
        .all()
    )
    return [_serialize_benchmark_run(db, r) for r in runs]


@router.get("/compare", response_model=Optional[BenchmarkRunResponse])
def get_latest_benchmark_comparison(
    run_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if run_id:
        run = (
            db.query(BenchmarkRun)
            .filter(BenchmarkRun.id == run_id, BenchmarkRun.user_id == current_user.id)
            .first()
        )
    else:
        run = (
            db.query(BenchmarkRun)
            .filter(BenchmarkRun.status == "COMPLETED", BenchmarkRun.user_id == current_user.id)
            .order_by(BenchmarkRun.created_at.desc())
            .first()
        )
    if not run:
        return None
    return _serialize_benchmark_run(db, run)
