"""Live Ollama integration tests (skipped automatically when Ollama/model is unavailable)."""

import pytest
from app.llm.ollama_client import OllamaService
from app.retrieval.retriever import RetrievedChunk


def _live_ollama_ready() -> bool:
    svc = OllamaService()
    status = svc.check_availability()
    return bool(status.get("reachable") and status.get("model_installed"))


@pytest.mark.skipif(not _live_ollama_ready(), reason="Live Ollama server or configured model unavailable")
def test_live_ollama_general_conversation():
    svc = OllamaService()
    res = svc.generate_general_answer("What is machine learning? Answer in two sentences.")
    assert len(res.answer.strip()) > 20
    assert res.latency_ms > 0


@pytest.mark.skipif(not _live_ollama_ready(), reason="Live Ollama server or configured model unavailable")
def test_live_ollama_grounded_generation():
    svc = OllamaService()
    chunk = RetrievedChunk(
        chunk_id="live_test_0",
        document_id="doc_live",
        document_name="live_policy.pdf",
        page_number=1,
        page_range="1",
        chunk_index=0,
        chunking_strategy="simple",
        text="DocuEval employees receive 22 days of annual paid vacation.",
        final_score=0.95,
        final_rank=1,
    )
    res = svc.generate_answer("How many days of annual paid vacation do DocuEval employees receive?", [chunk])
    assert "22" in res.answer
    assert res.latency_ms > 0
