"""System monitor and dashboard overview statistics endpoints."""

from pathlib import Path
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.config import get_settings
from app.database.integrity import check_storage_integrity
from app.database.session import get_db
from app.vectorstore.chroma_client import get_vector_store
from app.models.db_models import (
    BenchmarkResult,
    BenchmarkRun,
    ChatMessage,
    ChatSession,
    Document,
    DocumentChunk,
    EvaluationDataset,
    EvaluationQuestion,
    EvaluationRun,
    SystemEvent,
    User,
)

router = APIRouter(prefix="/monitor", tags=["Monitor"])


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


@router.get("/overview")
def get_dashboard_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    settings = get_settings()

    total_docs = (
        db.query(func.count(Document.id))
        .filter(Document.user_id == current_user.id)
        .scalar()
        or 0
    )
    processed_docs = (
        db.query(func.count(Document.id))
        .filter(Document.user_id == current_user.id, Document.status == "COMPLETED")
        .scalar()
        or 0
    )
    failed_docs = (
        db.query(func.count(Document.id))
        .filter(Document.user_id == current_user.id, Document.status == "FAILED")
        .scalar()
        or 0
    )
    total_chunks = (
        db.query(func.count(DocumentChunk.id))
        .join(Document, DocumentChunk.document_id == Document.id)
        .filter(Document.user_id == current_user.id)
        .scalar()
        or 0
    )
    total_questions = (
        db.query(func.count(EvaluationQuestion.id))
        .join(EvaluationDataset, EvaluationQuestion.dataset_id == EvaluationDataset.id)
        .filter(EvaluationDataset.user_id == current_user.id)
        .scalar()
        or 0
    )
    total_eval_runs = (
        db.query(func.count(EvaluationRun.id))
        .filter(EvaluationRun.user_id == current_user.id)
        .scalar()
        or 0
    )

    recent_docs = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.uploaded_at.desc())
        .limit(5)
        .all()
    )
    recent_queries = (
        db.query(ChatMessage)
        .join(ChatSession, ChatMessage.session_id == ChatSession.id)
        .filter(ChatSession.user_id == current_user.id, ChatMessage.role == "user")
        .order_by(ChatMessage.created_at.desc())
        .limit(5)
        .all()
    )
    latest_eval = (
        db.query(EvaluationRun)
        .filter(EvaluationRun.user_id == current_user.id)
        .order_by(EvaluationRun.created_at.desc())
        .first()
    )
    latest_benchmark = (
        db.query(BenchmarkRun)
        .filter(BenchmarkRun.user_id == current_user.id, BenchmarkRun.status == "COMPLETED")
        .order_by(BenchmarkRun.created_at.desc())
        .first()
    )
    latest_benchmark_results = []
    if latest_benchmark:
        latest_benchmark_results = (
            db.query(BenchmarkResult)
            .filter(BenchmarkResult.benchmark_run_id == latest_benchmark.id)
            .all()
        )

    recent_events = (
        db.query(SystemEvent)
        .order_by(SystemEvent.created_at.desc())
        .limit(20)
        .all()
    )

    return {
        "stats": {
            "total_documents": total_docs,
            "processed_documents": processed_docs,
            "failed_documents": failed_docs,
            "total_chunks": total_chunks,
            "total_questions": total_questions,
            "evaluation_runs": total_eval_runs,
        },
        "latest_evaluation": (
            {
                "id": latest_eval.id,
                "status": latest_eval.status,
                "strategy": latest_eval.retrieval_strategy,
                "recall_at_5": latest_eval.recall_at_5,
                "mrr": latest_eval.mrr,
                "faithfulness": latest_eval.faithfulness,
                "regression_passed": latest_eval.regression_passed,
                "created_at": latest_eval.created_at.isoformat(),
            }
            if latest_eval
            else None
        ),
        "latest_benchmark_results": [
            {
                "strategy": r.strategy,
                "recall_at_5": r.recall_at_5,
                "precision_at_5": r.precision_at_5,
                "mrr": r.mrr,
                "answer_correctness": r.answer_correctness,
                "faithfulness": r.faithfulness,
                "avg_retrieval_latency_ms": r.avg_retrieval_latency_ms,
            }
            for r in latest_benchmark_results
        ],
        "recent_documents": [
            {
                "id": d.id,
                "filename": d.original_filename,
                "status": d.status,
                "chunk_count": d.chunk_count,
                "uploaded_at": d.uploaded_at.isoformat(),
                "error_message": d.error_message,
            }
            for d in recent_docs
        ],
        "recent_queries": [
            {
                "id": q.id,
                "question": q.content,
                "strategy": q.retrieval_strategy,
                "created_at": q.created_at.isoformat(),
            }
            for q in recent_queries
        ],
        "recent_events": [
            {
                "id": e.id,
                "level": e.level,
                "component": e.component,
                "message": e.message,
                "created_at": e.created_at.isoformat(),
            }
            for e in recent_events
        ],
        "storage": {
            "uploads_bytes": _dir_size_bytes(settings.upload_path),
            "chroma_bytes": _dir_size_bytes(settings.chroma_path),
            "reports_bytes": _dir_size_bytes(settings.reports_path),
            "sqlite_bytes": settings.sqlite_path.stat().st_size if settings.sqlite_path.exists() else 0,
        },
    }


@router.get("/integrity")
def get_storage_integrity(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    vs = get_vector_store()
    return check_storage_integrity(db, vs)
