"""Unit and regression tests for the 50-question enterprise RAG benchmark."""

from pathlib import Path

from app.core.config import PROJECT_ROOT
from app.evaluation.benchmark_validator import validate_enterprise_dataset
from app.evaluation.enterprise_benchmark import check_enterprise_thresholds
from app.evaluation.retrieval_metrics import (
    hit_rate_at_k,
    latency_percentiles,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


def test_enterprise_dataset_is_valid_50_questions():
    dataset_dir = PROJECT_ROOT / "backend" / "data" / "evaluation" / "enterprise_rag"
    report = validate_enterprise_dataset(dataset_dir)
    assert report["valid"] is True
    assert report["documents"] == 18
    assert report["questions"] == 50
    assert report["categories"]["Unanswerable questions"] == 6


def test_retrieval_metrics_calculations():
    retrieved = ["DOC-002", "DOC-001", "DOC-003", "DOC-004"]
    relevant = ["DOC-002", "DOC-003"]
    grades = {"DOC-002": 3, "DOC-003": 2, "DOC-001": 0}

    assert recall_at_k(retrieved, relevant, k=4) == 1.0
    assert precision_at_k(retrieved, relevant, k=4) == 0.5
    assert hit_rate_at_k(retrieved, relevant, k=4) == 1.0
    assert reciprocal_rank(retrieved, relevant) == 1.0
    assert 0.9 < ndcg_at_k(retrieved, grades, k=4) <= 1.0

    lat = latency_percentiles([10.0, 20.0, 30.0, 40.0, 100.0])
    assert lat["p50_ms"] == 30.0
    assert lat["p95_ms"] == 100.0


def test_controlled_threshold_regression_detection():
    passing_payload = {
        "strategies": {
            "hybrid_rerank": {
                "recall_at_4": 0.9886,
                "mrr": 1.0,
                "ndcg_at_4": 0.9876,
            }
        }
    }
    assert check_enterprise_thresholds(passing_payload) == []

    failing_payload = {
        "strategies": {
            "hybrid_rerank": {
                "recall_at_4": 0.65,
                "mrr": 0.70,
                "ndcg_at_4": 0.60,
            }
        }
    }
    failures = check_enterprise_thresholds(failing_payload)
    assert len(failures) == 3


def test_enterprise_summary_endpoint(client):
    pwd = "StrongPassword123!"
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bench Tester",
            "email": "benchtester@example.com",
            "password": pwd,
            "confirm_password": pwd,
        },
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "benchtester@example.com", "password": pwd},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.get("/api/v1/evaluation/enterprise-summary", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["available"] is True
    assert data["dataset"]["questions"] == 50
    assert "hybrid_rerank" in data["strategies"]
