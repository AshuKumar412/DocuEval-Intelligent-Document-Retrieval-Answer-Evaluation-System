"""Automated tests for AI Conversation / Assistant (Tests B-G, deterministic with mocked Ollama)."""

from unittest.mock import MagicMock
import pymupdf as fitz

from app.embeddings.embedder import EmbeddingEngine
from app.ingestion.pipeline import process_document, save_uploaded_document
from app.llm.ollama_client import (
    LLMGenerationResult,
    ModelNotInstalledError,
    OllamaTimeoutError,
    OllamaUnavailableError,
)


def _auth_user(client, name: str, email: str):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "StrongPass!1",
            "confirm_password": "StrongPass!1",
        },
    )
    assert reg.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPass!1"})
    assert login.status_code == 200
    return reg.json()["id"], {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_general_and_zero_doc_document_mode(client, monkeypatch):
    _, headers = _auth_user(client, "Chat User", "chatuser@example.com")

    # 1. Document mode with 0 uploaded documents returns helpful guidance
    r_nodoc = client.post(
        "/api/v1/chat/ask",
        json={"question": "What is the leave policy?", "mode": "document"},
        headers=headers,
    )
    assert r_nodoc.status_code == 200
    data_nodoc = r_nodoc.json()
    assert data_nodoc["evidence_sufficient"] is False
    assert "uploaded and processed document" in data_nodoc["answer"].lower()

    # 2. General mode works without uploaded documents
    mock_ollama = MagicMock()
    mock_ollama.model = "llama3.2:3b"
    mock_ollama.generate_general_answer.return_value = LLMGenerationResult(
        answer="Machine learning is a subset of AI where systems learn patterns from data.",
        model_used="llama3.2:3b",
        latency_ms=25.0,
    )
    monkeypatch.setattr("app.api.v1.chat.get_ollama_service", lambda: mock_ollama)

    r_gen = client.post(
        "/api/v1/chat/ask",
        json={"question": "What is machine learning?", "mode": "general"},
        headers=headers,
    )
    assert r_gen.status_code == 200
    data_gen = r_gen.json()
    assert data_gen["mode"] == "general"
    assert data_gen["evidence_sufficient"] is True
    assert "machine learning" in data_gen["answer"].lower()
    assert data_gen["citations"] == []


def test_document_grounded_conversation_history_and_isolation(
    client, test_db_session, test_vector_store, temp_dirs, monkeypatch
):
    user_a_id, headers_a = _auth_user(client, "Alice Chat", "alicechat@example.com")
    _, headers_b = _auth_user(client, "Bob Chat", "bobchat@example.com")

    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text(
        (72, 72),
        "Acme Corp Remote Policy: Employees may work remotely up to 3 days per week. "
        "Core collaboration hours are 10:00 AM to 3:00 PM.",
    )
    pdf_bytes = pdf.tobytes()
    pdf.close()

    embedder = EmbeddingEngine(use_mock=True)
    doc = save_uploaded_document(
        test_db_session,
        filename="remote_policy.pdf",
        content_type="application/pdf",
        content=pdf_bytes,
        upload_dir=temp_dirs / "uploads",
        user_id=user_a_id,
    )
    process_document(doc.id, test_db_session, vector_store=test_vector_store, embedding_engine=embedder)

    # Patch chat retrieval to use isolated test_vector_store
    import app.api.v1.chat as chat_api
    orig_retrieve = chat_api.retrieve
    monkeypatch.setattr(
        chat_api,
        "retrieve",
        lambda **kwargs: orig_retrieve(**kwargs, vector_store=test_vector_store, embedding_engine=embedder),
    )

    mock_ollama = MagicMock()
    mock_ollama.model = "llama3.2:3b"
    mock_ollama.generate_answer.return_value = LLMGenerationResult(
        answer="Employees may work remotely up to 3 days per week [Source 1].",
        model_used="llama3.2:3b",
        latency_ms=30.0,
    )
    monkeypatch.setattr(chat_api, "get_ollama_service", lambda: mock_ollama)

    # Turn 1: Document-grounded question
    r1 = client.post(
        "/api/v1/chat/ask",
        json={"question": "How many days per week can employees work remotely?", "strategy": "hybrid_rerank"},
        headers=headers_a,
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["evidence_sufficient"] is True
    assert "3 days" in d1["answer"]
    assert len(d1["citations"]) >= 1
    assert d1["citations"][0]["verified"] is True
    session_id = d1["session_id"]

    # Turn 2: Follow-up in same conversation passes prior history
    mock_ollama.generate_answer.return_value = LLMGenerationResult(
        answer="Core collaboration hours are 10:00 AM to 3:00 PM [Source 1].",
        model_used="llama3.2:3b",
        latency_ms=28.0,
    )
    r2 = client.post(
        "/api/v1/chat/ask",
        json={
            "question": "What are the core collaboration hours?",
            "session_id": session_id,
            "strategy": "simple",
        },
        headers=headers_a,
    )
    assert r2.status_code == 200
    assert mock_ollama.generate_answer.call_args.kwargs["history"]
    assert len(mock_ollama.generate_answer.call_args.kwargs["history"]) == 2

    # History & session retrieval
    hist = client.get("/api/v1/chat/history", headers=headers_a)
    assert hist.status_code == 200
    assert any(s["id"] == session_id for s in hist.json())

    sess = client.get(f"/api/v1/chat/{session_id}", headers=headers_a)
    assert sess.status_code == 200
    assert len(sess.json()["messages"]) == 4

    # User B isolation: cannot read, continue, or delete User A's chat session
    assert client.get(f"/api/v1/chat/{session_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/chat/{session_id}", headers=headers_b).status_code == 404

    # Unsupported question does not call Ollama
    mock_ollama.generate_answer.reset_mock()
    r_unsup = client.post(
        "/api/v1/chat/ask",
        json={"question": "quantum chromodynamics gluon confinement", "strategy": "simple"},
        headers=headers_a,
    )
    assert r_unsup.status_code == 200
    assert r_unsup.json()["evidence_sufficient"] is False
    mock_ollama.generate_answer.assert_not_called()

    # Delete conversation
    assert client.delete(f"/api/v1/chat/{session_id}", headers=headers_a).status_code == 200


def test_chat_ollama_error_handling(client, monkeypatch):
    _, headers = _auth_user(client, "Err User", "erruser@example.com")

    mock_ollama = MagicMock()
    mock_ollama.model = "llama3.2:3b"
    monkeypatch.setattr("app.api.v1.chat.get_ollama_service", lambda: mock_ollama)

    mock_ollama.generate_general_answer.side_effect = OllamaUnavailableError("Ollama down")
    r_503 = client.post(
        "/api/v1/chat/ask",
        json={"question": "Hello", "mode": "general"},
        headers=headers,
    )
    assert r_503.status_code == 503

    mock_ollama.generate_general_answer.side_effect = ModelNotInstalledError("Model missing")
    r_424 = client.post(
        "/api/v1/chat/ask",
        json={"question": "Hello", "mode": "general"},
        headers=headers,
    )
    assert r_424.status_code == 424

    mock_ollama.generate_general_answer.side_effect = OllamaTimeoutError("Timed out")
    r_504 = client.post(
        "/api/v1/chat/ask",
        json={"question": "Hello", "mode": "general"},
        headers=headers,
    )
    assert r_504.status_code == 504
