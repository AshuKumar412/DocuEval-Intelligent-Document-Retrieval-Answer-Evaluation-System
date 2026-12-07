"""Evaluation dataset and evaluation run API endpoints."""

import csv
import io
import json
from typing import List
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database.session import get_db
from app.evaluation.runner import run_evaluation
from app.llm.ollama_client import ModelNotInstalledError, OllamaTimeoutError, OllamaUnavailableError
from app.models.db_models import EvaluationDataset, EvaluationQuestion, EvaluationResult, EvaluationRun, User
from app.retrieval.retriever import VALID_STRATEGIES
from app.schemas.evaluation import (
    EvaluationDatasetCreate,
    EvaluationDatasetDetailResponse,
    EvaluationDatasetResponse,
    EvaluationDatasetUpdate,
    EvaluationQuestionResponse,
    EvaluationResultSchema,
    EvaluationRunRequest,
    EvaluationRunResponse,
)

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])


def _add_questions_to_dataset(db: Session, dataset: EvaluationDataset, items: list) -> int:
    count = 0
    for q in items:
        sources = list(q.expected_sources or [])
        if q.expected_source and q.expected_source not in sources:
            sources.append(q.expected_source)
        db.add(
            EvaluationQuestion(
                dataset_id=dataset.id,
                question=q.question.strip(),
                expected_answer=q.expected_answer.strip(),
                expected_source=q.expected_source,
                expected_sources=sources,
                expected_pages=q.expected_pages or [],
                relevant_chunk_ids=q.relevant_chunk_ids or [],
                reference_text=q.reference_text,
            )
        )
        count += 1
    return count


@router.get("/datasets", response_model=List[EvaluationDatasetResponse])
def list_datasets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(EvaluationDataset)
        .filter(EvaluationDataset.user_id == current_user.id)
        .order_by(EvaluationDataset.created_at.desc())
        .all()
    )


@router.post("/datasets", response_model=EvaluationDatasetDetailResponse, status_code=status.HTTP_201_CREATED)
def create_dataset(
    payload: EvaluationDatasetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = (
        db.query(EvaluationDataset)
        .filter(EvaluationDataset.name == payload.name, EvaluationDataset.user_id == current_user.id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Dataset with name '{payload.name}' already exists.",
        )

    dataset = EvaluationDataset(
        user_id=current_user.id,
        name=payload.name.strip(),
        description=payload.description,
        question_count=len(payload.questions),
    )
    db.add(dataset)
    db.flush()
    _add_questions_to_dataset(db, dataset, payload.questions)
    db.commit()
    db.refresh(dataset)
    questions = db.query(EvaluationQuestion).filter(EvaluationQuestion.dataset_id == dataset.id).all()
    return EvaluationDatasetDetailResponse(
        **EvaluationDatasetResponse.model_validate(dataset).model_dump(),
        questions=[EvaluationQuestionResponse.model_validate(q) for q in questions],
    )


@router.post("/datasets/import", response_model=EvaluationDatasetDetailResponse, status_code=status.HTTP_201_CREATED)
async def import_dataset(
    name: str = Form(...),
    description: str = Form(default=""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = (
        db.query(EvaluationDataset)
        .filter(EvaluationDataset.name == name.strip(), EvaluationDataset.user_id == current_user.id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Dataset with name '{name}' already exists.",
        )

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded dataset file is empty.")

    filename = (file.filename or "").lower()
    records = []

    try:
        text = raw.decode("utf-8-sig")
        if filename.endswith(".json"):
            parsed = json.loads(text)
            if isinstance(parsed, dict) and "questions" in parsed:
                parsed = parsed["questions"]
            if not isinstance(parsed, list):
                raise ValueError("JSON must be a list of question objects or contain a 'questions' list.")
            records = parsed
        elif filename.endswith(".csv"):
            reader = csv.DictReader(io.StringIO(text))
            for row in reader:
                pages_raw = row.get("expected_pages", "")
                pages = [int(p.strip()) for p in pages_raw.split(",") if p.strip().isdigit()] if pages_raw else []
                chunks_raw = row.get("relevant_chunk_ids", "")
                chunks = [c.strip() for c in chunks_raw.split(",") if c.strip()] if chunks_raw else []
                records.append(
                    {
                        "question": row.get("question", ""),
                        "expected_answer": row.get("expected_answer", ""),
                        "expected_source": row.get("expected_source") or None,
                        "expected_pages": pages,
                        "relevant_chunk_ids": chunks,
                        "reference_text": row.get("reference_text") or None,
                    }
                )
        else:
            raise ValueError("Only .json and .csv dataset imports are supported.")
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid dataset file: {exc}")

    if not records:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No valid records found in file.")

    dataset = EvaluationDataset(
        user_id=current_user.id,
        name=name.strip(),
        description=description or None,
        question_count=0,
    )
    db.add(dataset)
    db.flush()

    valid_count = 0
    for rec in records:
        q_text = str(rec.get("question", "")).strip()
        a_text = str(rec.get("expected_answer", "")).strip()
        if not q_text or not a_text:
            continue
        exp_src = rec.get("expected_source")
        exp_srcs = list(rec.get("expected_sources") or [])
        if exp_src and exp_src not in exp_srcs:
            exp_srcs.append(exp_src)
        db.add(
            EvaluationQuestion(
                dataset_id=dataset.id,
                question=q_text,
                expected_answer=a_text,
                expected_source=exp_src,
                expected_sources=exp_srcs,
                expected_pages=rec.get("expected_pages") or [],
                relevant_chunk_ids=rec.get("relevant_chunk_ids") or [],
                reference_text=rec.get("reference_text"),
            )
        )
        valid_count += 1

    if valid_count == 0:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No records contained both 'question' and 'expected_answer'.",
        )

    dataset.question_count = valid_count
    db.commit()
    db.refresh(dataset)
    questions = db.query(EvaluationQuestion).filter(EvaluationQuestion.dataset_id == dataset.id).all()
    return EvaluationDatasetDetailResponse(
        **EvaluationDatasetResponse.model_validate(dataset).model_dump(),
        questions=[EvaluationQuestionResponse.model_validate(q) for q in questions],
    )


@router.get("/datasets/{dataset_id}", response_model=EvaluationDatasetDetailResponse)
def get_dataset(
    dataset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = (
        db.query(EvaluationDataset)
        .filter(EvaluationDataset.id == dataset_id, EvaluationDataset.user_id == current_user.id)
        .first()
    )
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    questions = db.query(EvaluationQuestion).filter(EvaluationQuestion.dataset_id == dataset_id).all()
    return EvaluationDatasetDetailResponse(
        **EvaluationDatasetResponse.model_validate(dataset).model_dump(),
        questions=[EvaluationQuestionResponse.model_validate(q) for q in questions],
    )


@router.put("/datasets/{dataset_id}", response_model=EvaluationDatasetDetailResponse)
def update_dataset(
    dataset_id: str,
    payload: EvaluationDatasetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = (
        db.query(EvaluationDataset)
        .filter(EvaluationDataset.id == dataset_id, EvaluationDataset.user_id == current_user.id)
        .first()
    )
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    if payload.name is not None:
        dataset.name = payload.name.strip()
    if payload.description is not None:
        dataset.description = payload.description
    if payload.questions is not None:
        db.query(EvaluationQuestion).filter(EvaluationQuestion.dataset_id == dataset_id).delete()
        count = _add_questions_to_dataset(db, dataset, payload.questions)
        dataset.question_count = count

    db.commit()
    db.refresh(dataset)
    questions = db.query(EvaluationQuestion).filter(EvaluationQuestion.dataset_id == dataset_id).all()
    return EvaluationDatasetDetailResponse(
        **EvaluationDatasetResponse.model_validate(dataset).model_dump(),
        questions=[EvaluationQuestionResponse.model_validate(q) for q in questions],
    )


@router.delete("/datasets/{dataset_id}")
def delete_dataset(
    dataset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = (
        db.query(EvaluationDataset)
        .filter(EvaluationDataset.id == dataset_id, EvaluationDataset.user_id == current_user.id)
        .first()
    )
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    db.delete(dataset)
    db.commit()
    return {"status": "deleted", "dataset_id": dataset_id}


@router.post("/run", response_model=EvaluationRunResponse)
def trigger_evaluation(
    payload: EvaluationRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.strategy not in VALID_STRATEGIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid strategy '{payload.strategy}'.",
        )
    dataset = (
        db.query(EvaluationDataset)
        .filter(EvaluationDataset.id == payload.dataset_id, EvaluationDataset.user_id == current_user.id)
        .first()
    )
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    try:
        run = run_evaluation(
            db=db,
            dataset_id=payload.dataset_id,
            strategy=payload.strategy,
            top_k=payload.top_k,
            evaluate_answers=payload.evaluate_answers,
            user_id=current_user.id,
        )
        return run
    except OllamaUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except ModelNotInstalledError as exc:
        raise HTTPException(status_code=status.HTTP_424_FAILED_DEPENDENCY, detail=str(exc))
    except OllamaTimeoutError as exc:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/runs", response_model=List[EvaluationRunResponse])
def list_evaluation_runs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(EvaluationRun)
        .filter(EvaluationRun.user_id == current_user.id)
        .order_by(EvaluationRun.created_at.desc())
        .all()
    )


@router.get("/runs/{run_id}", response_model=EvaluationRunResponse)
def get_evaluation_run(
    run_id: str,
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
    return run


@router.get("/runs/{run_id}/results", response_model=List[EvaluationResultSchema])
def get_evaluation_run_results(
    run_id: str,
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
    return db.query(EvaluationResult).filter(EvaluationResult.run_id == run_id).all()


@router.get("/enterprise-summary")
def get_enterprise_benchmark_summary(
    current_user: User = Depends(get_current_user),
):
    """Return the pre-computed 50-question enterprise RAG benchmark summary."""
    from app.core.config import PROJECT_ROOT

    results_dir = PROJECT_ROOT / "evaluation" / "results"
    comp_path = results_dir / "strategy_comparison.json"
    if not comp_path.exists():
        return {"available": False, "strategies": {}, "dataset": None}

    data = json.loads(comp_path.read_text(encoding="utf-8"))
    return {
        "available": True,
        "generated_at": data.get("generated_at"),
        "top_k": data.get("top_k", 4),
        "dataset": data.get("dataset"),
        "strategies": data.get("strategies", {}),
        "ollama_evaluation": data.get("ollama_evaluation"),
    }
