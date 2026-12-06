"""Evaluation runner executing retrieval & answer evaluation over a dataset."""

import time
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from app.citations.verifier import verify_citations
from app.core.config import get_settings
from app.core.logging import logger
from app.embeddings.embedder import EmbeddingEngine, get_embedding_engine
from app.evaluation.metrics import (
    check_regression,
    compute_retrieval_metrics,
    evaluate_answer_correctness,
    evaluate_faithfulness,
)
from app.llm.ollama_client import OllamaError, OllamaService, get_ollama_service
from app.models.db_models import (
    Document,
    EvaluationDataset,
    EvaluationQuestion,
    EvaluationResult,
    EvaluationRun,
)
from app.monitoring.events import record_event
from app.retrieval.retriever import VALID_STRATEGIES, retrieve
from app.vectorstore.chroma_client import ChromaVectorStore, get_vector_store


def run_evaluation(
    db: Session,
    dataset_id: str,
    strategy: str = "hybrid_rerank",
    top_k: int = 5,
    evaluate_answers: bool = True,
    vector_store: Optional[ChromaVectorStore] = None,
    embedding_engine: Optional[EmbeddingEngine] = None,
    ollama_service: Optional[OllamaService] = None,
    user_id: Optional[str] = None,
) -> EvaluationRun:
    """Execute evaluation over all questions in a dataset and persist results."""
    if strategy not in VALID_STRATEGIES:
        raise ValueError(f"Invalid strategy '{strategy}'. Must be one of {VALID_STRATEGIES}.")

    dataset = db.query(EvaluationDataset).filter(EvaluationDataset.id == dataset_id).first()
    if not dataset:
        raise ValueError(f"Evaluation dataset '{dataset_id}' not found.")

    questions = (
        db.query(EvaluationQuestion)
        .filter(EvaluationQuestion.dataset_id == dataset_id)
        .order_by(EvaluationQuestion.created_at.asc())
        .all()
    )
    if not questions:
        raise ValueError(f"Evaluation dataset '{dataset.name}' contains 0 questions.")

    settings = get_settings()
    embedder = embedding_engine or get_embedding_engine()
    vs = vector_store or get_vector_store()
    ollama = ollama_service or get_ollama_service()

    run = EvaluationRun(
        user_id=user_id,
        dataset_id=dataset.id,
        retrieval_strategy=strategy,
        top_k=top_k,
        evaluate_answers=evaluate_answers,
        status="RUNNING",
        total_questions=len(questions),
        config_snapshot={
            "chunk_size": settings.DEFAULT_CHUNK_SIZE,
            "chunk_overlap": settings.DEFAULT_CHUNK_OVERLAP,
            "rrf_k": settings.RRF_K,
            "vector_weight": settings.VECTOR_WEIGHT,
            "bm25_weight": settings.BM25_WEIGHT,
            "similarity_threshold": settings.SIMILARITY_THRESHOLD,
        },
        model_info={
            "embedding_model": embedder.model_name,
            "reranker_model": settings.RERANKER_MODEL,
            "llm_model": ollama.model if evaluate_answers else None,
        },
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    t_run_start = time.perf_counter()
    r1_list, r3_list, r5_list = [], [], []
    p1_list, p3_list, p5_list = [], [], []
    mrr_list = []
    corr_list, faith_list = [], []
    ret_lat_list, gen_lat_list = [], []
    passed_count = 0

    scoped_doc_ids = None
    if user_id is not None:
        scoped_doc_ids = [
            row[0]
            for row in db.query(Document.id)
            .filter(Document.user_id == user_id, Document.status == "COMPLETED")
            .all()
        ]

    try:
        for q in questions:
            expected_sources = list(q.expected_sources or [])
            if q.expected_source and q.expected_source not in expected_sources:
                expected_sources.append(q.expected_source)
            expected_pages = list(q.expected_pages or [])
            relevant_chunk_ids = list(q.relevant_chunk_ids or [])

            ret_out = retrieve(
                db=db,
                query=q.question,
                strategy=strategy,
                top_k=max(top_k, 5),
                document_ids=scoped_doc_ids,
                vector_store=vs,
                embedding_engine=embedder,
            )
            ret_lat_list.append(ret_out.latency_ms)

            ret_metrics = compute_retrieval_metrics(
                retrieved=ret_out.results,
                expected_sources=expected_sources,
                expected_pages=expected_pages,
                relevant_chunk_ids=relevant_chunk_ids,
                reference_text=q.reference_text,
            )

            r1_list.append(ret_metrics["recall_at_1"])
            r3_list.append(ret_metrics["recall_at_3"])
            r5_list.append(ret_metrics["recall_at_5"])
            p1_list.append(ret_metrics["precision_at_1"])
            p3_list.append(ret_metrics["precision_at_3"])
            p5_list.append(ret_metrics["precision_at_5"])
            mrr_list.append(ret_metrics["reciprocal_rank"])

            citations = verify_citations(db, ret_out.results[:top_k])
            generated_answer = None
            correctness = None
            faithfulness = None
            gen_latency = None

            if evaluate_answers:
                gen_res = ollama.generate_answer(q.question, ret_out.results[:top_k])
                generated_answer = gen_res.answer
                gen_latency = gen_res.latency_ms
                gen_lat_list.append(gen_latency)

                correctness = evaluate_answer_correctness(
                    generated_answer, q.expected_answer, embedder
                )
                faithfulness = evaluate_faithfulness(
                    generated_answer,
                    [c.text for c in ret_out.results[:top_k]],
                    embedder,
                )
                corr_list.append(correctness)
                faith_list.append(faithfulness)

            q_passed = ret_metrics["recall_at_5"] > 0.0 and (
                not evaluate_answers or (faithfulness is not None and faithfulness >= settings.MIN_FAITHFULNESS)
            )
            if q_passed:
                passed_count += 1

            res_row = EvaluationResult(
                run_id=run.id,
                question_id=q.id,
                question_text=q.question,
                expected_answer=q.expected_answer,
                generated_answer=generated_answer,
                retrieved_sources=[c.document_name for c in ret_out.results[:top_k]],
                retrieved_chunk_ids=[c.chunk_id for c in ret_out.results[:top_k]],
                citations=[asdict(c) for c in citations],
                recall_at_1=ret_metrics["recall_at_1"],
                recall_at_3=ret_metrics["recall_at_3"],
                recall_at_5=ret_metrics["recall_at_5"],
                precision_at_1=ret_metrics["precision_at_1"],
                precision_at_3=ret_metrics["precision_at_3"],
                precision_at_5=ret_metrics["precision_at_5"],
                reciprocal_rank=ret_metrics["reciprocal_rank"],
                answer_correctness=correctness,
                faithfulness=faithfulness,
                retrieval_latency_ms=ret_out.latency_ms,
                generation_latency_ms=gen_latency,
                passed=q_passed,
            )
            db.add(res_row)

        n = len(questions)
        run.recall_at_1 = round(sum(r1_list) / n, 4)
        run.recall_at_3 = round(sum(r3_list) / n, 4)
        run.recall_at_5 = round(sum(r5_list) / n, 4)
        run.precision_at_1 = round(sum(p1_list) / n, 4)
        run.precision_at_3 = round(sum(p3_list) / n, 4)
        run.precision_at_5 = round(sum(p5_list) / n, 4)
        run.mrr = round(sum(mrr_list) / n, 4)
        run.avg_retrieval_latency_ms = round(sum(ret_lat_list) / n, 2)

        if evaluate_answers and corr_list:
            run.answer_correctness = round(sum(corr_list) / len(corr_list), 4)
            run.faithfulness = round(sum(faith_list) / len(faith_list), 4)
            run.avg_generation_latency_ms = round(sum(gen_lat_list) / len(gen_lat_list), 2)

        reg_passed, reg_details = check_regression(
            recall_at_5=run.recall_at_5,
            mrr=run.mrr,
            faithfulness=run.faithfulness,
            total_questions=n,
            min_recall_at_5=settings.MIN_RECALL_AT_5,
            min_mrr=settings.MIN_MRR,
            min_faithfulness=settings.MIN_FAITHFULNESS,
            evaluate_answers=evaluate_answers,
        )

        run.regression_passed = reg_passed
        run.regression_details = reg_details
        run.passed_questions = passed_count
        run.failed_questions = n - passed_count
        run.execution_time_ms = round((time.perf_counter() - t_run_start) * 1000.0, 2)
        run.status = "COMPLETED"
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)

        record_event(
            db,
            "INFO",
            "evaluation",
            f"Evaluation run {run.id} completed ({strategy}): Recall@5={run.recall_at_5}, MRR={run.mrr}",
            {"run_id": run.id, "regression_passed": reg_passed},
        )
        return run

    except OllamaError as exc:
        logger.error("Evaluation run %s failed due to Ollama error: %s", run.id, exc)
        run.status = "FAILED"
        run.error_message = str(exc)
        run.execution_time_ms = round((time.perf_counter() - t_run_start) * 1000.0, 2)
        db.commit()
        db.refresh(run)
        raise
    except Exception as exc:
        logger.error("Evaluation run %s failed: %s", run.id, exc)
        run.status = "FAILED"
        run.error_message = str(exc)
        run.execution_time_ms = round((time.perf_counter() - t_run_start) * 1000.0, 2)
        db.commit()
        db.refresh(run)
        raise
