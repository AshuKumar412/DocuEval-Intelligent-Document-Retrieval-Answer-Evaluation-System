"""Tests for evaluation metrics, runner, regression detection, and benchmarks."""

from unittest.mock import MagicMock
import fitz

from app.benchmark.runner import compute_best_per_metric, run_benchmark
from app.embeddings.embedder import EmbeddingEngine
from app.evaluation.metrics import check_regression, compute_retrieval_metrics
from app.evaluation.runner import run_evaluation
from app.ingestion.pipeline import process_document, save_uploaded_document
from app.llm.ollama_client import LLMGenerationResult
from app.models.db_models import EvaluationDataset, EvaluationQuestion


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    p = doc.new_page()
    p.insert_text((72, 72), text)
    b = doc.tobytes()
    doc.close()
    return b


def test_retrieval_metrics_and_regression():
    from app.retrieval.retriever import RetrievedChunk

    chunks = [
        RetrievedChunk(
            chunk_id="c1", document_id="d1", document_name="other.pdf",
            page_number=1, page_range="1", chunk_index=0, chunking_strategy="simple", text="unrelated",
        ),
        RetrievedChunk(
            chunk_id="c2", document_id="d2", document_name="policy.pdf",
            page_number=2, page_range="2", chunk_index=0, chunking_strategy="simple", text="parental leave 16 weeks",
        ),
    ]
    m = compute_retrieval_metrics(
        retrieved=chunks,
        expected_sources=["policy.pdf"],
        expected_pages=[2],
        relevant_chunk_ids=[],
    )
    assert m["recall_at_1"] == 0.0
    assert m["recall_at_3"] == 1.0
    assert m["precision_at_1"] == 0.0
    assert m["reciprocal_rank"] == 0.5

    passed, details = check_regression(
        recall_at_5=0.80, mrr=0.65, faithfulness=0.75,
        total_questions=5, min_recall_at_5=0.75, min_mrr=0.60, min_faithfulness=0.70,
        evaluate_answers=True,
    )
    assert passed is True

    failed, details2 = check_regression(
        recall_at_5=0.40, mrr=0.65, faithfulness=0.75,
        total_questions=5, min_recall_at_5=0.75, min_mrr=0.60, min_faithfulness=0.70,
        evaluate_answers=True,
    )
    assert failed is False
    assert details2["recall_at_5"]["passed"] is False


def test_evaluation_runner_with_mocked_llm(test_db_session, test_vector_store, temp_dirs):
    embedder = EmbeddingEngine(use_mock=True)
    pdf_bytes = _make_pdf("Company security policy requires MFA on all cloud accounts and VPN access.")
    doc = save_uploaded_document(
        test_db_session, "security.pdf", "application/pdf", pdf_bytes, upload_dir=temp_dirs / "uploads"
    )
    process_document(doc.id, test_db_session, vector_store=test_vector_store, embedding_engine=embedder)

    ds = EvaluationDataset(name="Security QA", description="Test dataset", question_count=1)
    test_db_session.add(ds)
    test_db_session.flush()
    test_db_session.add(
        EvaluationQuestion(
            dataset_id=ds.id,
            question="Does company security policy require MFA?",
            expected_answer="Yes, MFA is required on all cloud accounts and VPN access.",
            expected_source="security.pdf",
            expected_sources=["security.pdf"],
            expected_pages=[1],
        )
    )
    test_db_session.commit()

    mock_ollama = MagicMock()
    mock_ollama.model = "mock-llama3.2:3b"
    mock_ollama.generate_answer.return_value = LLMGenerationResult(
        answer="Company security policy requires MFA on all cloud accounts and VPN access.",
        model_used="mock-llama3.2:3b",
        latency_ms=42.0,
    )

    run = run_evaluation(
        db=test_db_session,
        dataset_id=ds.id,
        strategy="hybrid_rerank",
        top_k=3,
        evaluate_answers=True,
        vector_store=test_vector_store,
        embedding_engine=embedder,
        ollama_service=mock_ollama,
    )
    assert run.status == "COMPLETED"
    assert run.recall_at_5 == 1.0
    assert run.mrr == 1.0
    assert run.answer_correctness is not None and run.answer_correctness > 0.7
    assert run.faithfulness is not None and run.faithfulness > 0.5
    assert run.regression_passed is True


def test_benchmark_four_strategies_and_api_endpoints(client, test_db_session, test_vector_store, temp_dirs):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Benchmark User",
            "email": "bench@example.com",
            "password": "StrongPass!1",
            "confirm_password": "StrongPass!1",
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["id"]
    login = client.post("/api/v1/auth/login", json={"email": "bench@example.com", "password": "StrongPass!1"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    embedder = EmbeddingEngine(use_mock=True)
    pdf_bytes = _make_pdf("DocuEval supports four retrieval strategies: simple, semantic, hybrid, and hybrid_rerank.")
    doc = save_uploaded_document(
        test_db_session,
        "arch.pdf",
        "application/pdf",
        pdf_bytes,
        upload_dir=temp_dirs / "uploads",
        user_id=user_id,
    )
    process_document(doc.id, test_db_session, vector_store=test_vector_store, embedding_engine=embedder)

    ds = EvaluationDataset(user_id=user_id, name="Arch QA", description="Benchmark test", question_count=1)
    test_db_session.add(ds)
    test_db_session.flush()
    test_db_session.add(
        EvaluationQuestion(
            dataset_id=ds.id,
            question="Which retrieval strategies does DocuEval support?",
            expected_answer="simple, semantic, hybrid, and hybrid_rerank.",
            expected_source="arch.pdf",
            expected_sources=["arch.pdf"],
            expected_pages=[1],
        )
    )
    test_db_session.commit()

    # Patch get_vector_store for benchmark runner via app state or direct run_benchmark
    import app.evaluation.runner as eval_runner
    orig_vs = eval_runner.get_vector_store
    eval_runner.get_vector_store = lambda: test_vector_store
    try:
        bm = run_benchmark(
            db=test_db_session,
            dataset_id=ds.id,
            strategies=["simple", "semantic", "hybrid", "hybrid_rerank"],
            top_k=3,
            evaluate_answers=False,
            user_id=user_id,
        )
    finally:
        eval_runner.get_vector_store = orig_vs

    assert bm.status == "COMPLETED"
    assert len(bm.results) == 4
    best = compute_best_per_metric(bm.results)
    assert "recall_at_5" in best
    assert "avg_retrieval_latency_ms" in best

    # Verify API endpoints for benchmark, reports, monitor, settings
    res_list = client.get("/api/v1/benchmark/results", headers=headers)
    assert res_list.status_code == 200
    assert len(res_list.json()) >= 1

    rep_json = client.get(f"/api/v1/reports/benchmark/{bm.id}?format=json", headers=headers)
    assert rep_json.status_code == 200
    assert rep_json.json()["benchmark_run_id"] == bm.id

    rep_csv = client.get(f"/api/v1/reports/benchmark/{bm.id}?format=csv", headers=headers)
    assert rep_csv.status_code == 200
    assert "strategy,recall_at_1" in rep_csv.text

    mon = client.get("/api/v1/monitor/overview", headers=headers)
    assert mon.status_code == 200
    assert mon.json()["stats"]["total_documents"] >= 1

    sett = client.get("/api/v1/settings", headers=headers)
    assert sett.status_code == 200
    assert "ollama_model" in sett.json()
