"""Report export endpoints (CSV and JSON) for evaluation and benchmark runs."""

import csv
import io
import json
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.db_models import BenchmarkResult, BenchmarkRun, EvaluationResult, EvaluationRun, User

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/evaluation/{run_id}")
def export_evaluation_report(
    run_id: str,
    format: str = Query(default="json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    run = (
        db.query(EvaluationRun)
        .filter(EvaluationRun.id == run_id, EvaluationRun.user_id == current_user.id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation run not found.")

    results = db.query(EvaluationResult).filter(EvaluationResult.run_id == run_id).all()
    settings = get_settings()
    settings.reports_path.mkdir(parents=True, exist_ok=True)

    if format == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "question_id",
            "question_text",
            "expected_answer",
            "generated_answer",
            "recall_at_1",
            "recall_at_3",
            "recall_at_5",
            "precision_at_1",
            "precision_at_3",
            "precision_at_5",
            "reciprocal_rank",
            "answer_correctness",
            "faithfulness",
            "retrieval_latency_ms",
            "generation_latency_ms",
            "passed",
        ])
        for r in results:
            writer.writerow([
                r.question_id,
                r.question_text,
                r.expected_answer,
                r.generated_answer or "",
                r.recall_at_1,
                r.recall_at_3,
                r.recall_at_5,
                r.precision_at_1,
                r.precision_at_3,
                r.precision_at_5,
                r.reciprocal_rank,
                r.answer_correctness if r.answer_correctness is not None else "",
                r.faithfulness if r.faithfulness is not None else "",
                r.retrieval_latency_ms,
                r.generation_latency_ms if r.generation_latency_ms is not None else "",
                r.passed,
            ])
        csv_content = buf.getvalue()
        (settings.reports_path / f"evaluation_{run_id}.csv").write_text(csv_content, encoding="utf-8")
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="evaluation_{run_id}.csv"'},
        )

    payload = {
        "run_id": run.id,
        "dataset_id": run.dataset_id,
        "strategy": run.retrieval_strategy,
        "status": run.status,
        "regression_passed": run.regression_passed,
        "regression_details": run.regression_details,
        "metrics": {
            "recall_at_1": run.recall_at_1,
            "recall_at_3": run.recall_at_3,
            "recall_at_5": run.recall_at_5,
            "precision_at_1": run.precision_at_1,
            "precision_at_3": run.precision_at_3,
            "precision_at_5": run.precision_at_5,
            "mrr": run.mrr,
            "answer_correctness": run.answer_correctness,
            "faithfulness": run.faithfulness,
            "avg_retrieval_latency_ms": run.avg_retrieval_latency_ms,
            "avg_generation_latency_ms": run.avg_generation_latency_ms,
        },
        "total_questions": run.total_questions,
        "passed_questions": run.passed_questions,
        "failed_questions": run.failed_questions,
        "results": [
            {
                "question_id": r.question_id,
                "question_text": r.question_text,
                "expected_answer": r.expected_answer,
                "generated_answer": r.generated_answer,
                "retrieved_sources": r.retrieved_sources,
                "recall_at_5": r.recall_at_5,
                "precision_at_5": r.precision_at_5,
                "reciprocal_rank": r.reciprocal_rank,
                "answer_correctness": r.answer_correctness,
                "faithfulness": r.faithfulness,
                "passed": r.passed,
            }
            for r in results
        ],
    }
    json_content = json.dumps(payload, indent=2)
    (settings.reports_path / f"evaluation_{run_id}.json").write_text(json_content, encoding="utf-8")
    return Response(
        content=json_content,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="evaluation_{run_id}.json"'},
    )


@router.get("/benchmark/{run_id}")
def export_benchmark_report(
    run_id: str,
    format: str = Query(default="json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    bm_run = (
        db.query(BenchmarkRun)
        .filter(BenchmarkRun.id == run_id, BenchmarkRun.user_id == current_user.id)
        .first()
    )
    if not bm_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Benchmark run not found.")

    results = db.query(BenchmarkResult).filter(BenchmarkResult.benchmark_run_id == run_id).all()
    settings = get_settings()
    settings.reports_path.mkdir(parents=True, exist_ok=True)

    if format == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "strategy",
            "recall_at_1",
            "recall_at_3",
            "recall_at_5",
            "precision_at_1",
            "precision_at_3",
            "precision_at_5",
            "mrr",
            "answer_correctness",
            "faithfulness",
            "avg_retrieval_latency_ms",
            "avg_generation_latency_ms",
            "regression_passed",
        ])
        for r in results:
            writer.writerow([
                r.strategy,
                r.recall_at_1,
                r.recall_at_3,
                r.recall_at_5,
                r.precision_at_1,
                r.precision_at_3,
                r.precision_at_5,
                r.mrr,
                r.answer_correctness if r.answer_correctness is not None else "",
                r.faithfulness if r.faithfulness is not None else "",
                r.avg_retrieval_latency_ms,
                r.avg_generation_latency_ms if r.avg_generation_latency_ms is not None else "",
                r.regression_passed,
            ])
        csv_content = buf.getvalue()
        (settings.reports_path / f"benchmark_{run_id}.csv").write_text(csv_content, encoding="utf-8")
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="benchmark_{run_id}.csv"'},
        )

    payload = {
        "benchmark_run_id": bm_run.id,
        "dataset_id": bm_run.dataset_id,
        "strategies": bm_run.strategies,
        "top_k": bm_run.top_k,
        "status": bm_run.status,
        "hardware_info": bm_run.hardware_info,
        "config_snapshot": bm_run.config_snapshot,
        "results": [
            {
                "strategy": r.strategy,
                "recall_at_1": r.recall_at_1,
                "recall_at_3": r.recall_at_3,
                "recall_at_5": r.recall_at_5,
                "precision_at_1": r.precision_at_1,
                "precision_at_3": r.precision_at_3,
                "precision_at_5": r.precision_at_5,
                "mrr": r.mrr,
                "answer_correctness": r.answer_correctness,
                "faithfulness": r.faithfulness,
                "avg_retrieval_latency_ms": r.avg_retrieval_latency_ms,
                "avg_generation_latency_ms": r.avg_generation_latency_ms,
                "regression_passed": r.regression_passed,
            }
            for r in results
        ],
    }
    json_content = json.dumps(payload, indent=2)
    (settings.reports_path / f"benchmark_{run_id}.json").write_text(json_content, encoding="utf-8")
    return Response(
        content=json_content,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="benchmark_{run_id}.json"'},
    )
