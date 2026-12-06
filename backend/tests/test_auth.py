"""Authentication, JWT, protected endpoint, and multi-user isolation tests."""

from datetime import timedelta
import pymupdf as fitz

from app.core.auth import create_access_token
from app.embeddings.embedder import EmbeddingEngine
from app.ingestion.pipeline import process_document, save_uploaded_document


def _register_and_login(client, name: str, email: str, password: str = "StrongPass!1"):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert "hashed_password" not in data
    assert data["email"] == email.lower()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    return data["id"], {"Authorization": f"Bearer {token}"}


def test_registration_validation_and_login_flow(client):
    # Invalid email
    r_bad_email = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice",
            "email": "not-an-email",
            "password": "StrongPass!1",
            "confirm_password": "StrongPass!1",
        },
    )
    assert r_bad_email.status_code == 400

    # Too-short password (Pydantic 422) & weak 8-char password (400)
    r_short = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice",
            "email": "alice@example.com",
            "password": "weak",
            "confirm_password": "weak",
        },
    )
    assert r_short.status_code == 422

    r_weak = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice",
            "email": "alice@example.com",
            "password": "weakpassword",
            "confirm_password": "weakpassword",
        },
    )
    assert r_weak.status_code == 400

    # Successful registration + login
    user_id, headers = _register_and_login(client, "Alice Smith", "alice@example.com")

    # Duplicate email rejected
    r_dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice Two",
            "email": "alice@example.com",
            "password": "StrongPass!1",
            "confirm_password": "StrongPass!1",
        },
    )
    assert r_dup.status_code == 409

    # Incorrect password rejected with generic error
    r_wrong = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword!9"},
    )
    assert r_wrong.status_code == 401
    assert r_wrong.json()["detail"] == "Invalid email or password."

    # /auth/me works with Bearer token
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["id"] == user_id

    # Expired token rejected
    expired_tok = create_access_token(
        user_id=user_id,
        email="alice@example.com",
        expires_delta=timedelta(minutes=-5),
    )
    r_exp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_tok}"})
    assert r_exp.status_code == 401

    # Logout clears cookie
    r_out = client.post("/api/v1/auth/logout")
    assert r_out.status_code == 200
    assert r_out.json()["status"] == "logged_out"


def test_unauthorized_rejection_and_user_isolation(client, test_db_session, test_vector_store, temp_dirs):
    # Unauthenticated requests to protected routes must return 401
    assert client.get("/api/v1/documents").status_code == 401
    assert client.get("/api/v1/monitor/overview").status_code == 401
    assert client.get("/api/v1/settings").status_code == 401

    user_a_id, headers_a = _register_and_login(client, "User A", "usera@example.com")
    user_b_id, headers_b = _register_and_login(client, "User B", "userb@example.com")

    # User A uploads and processes a private document
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Confidential Project Alpha budget is 450000 INR.")
    pdf_bytes = pdf.tobytes()
    pdf.close()

    embedder = EmbeddingEngine(use_mock=True)
    doc_a = save_uploaded_document(
        test_db_session,
        filename="alpha_secret.pdf",
        content_type="application/pdf",
        content=pdf_bytes,
        upload_dir=temp_dirs / "uploads",
        user_id=user_a_id,
    )
    process_document(doc_a.id, test_db_session, vector_store=test_vector_store, embedding_engine=embedder)

    # User A sees the document; User B does not
    list_a = client.get("/api/v1/documents", headers=headers_a)
    assert list_a.status_code == 200
    assert list_a.json()["total"] == 1

    list_b = client.get("/api/v1/documents", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.json()["total"] == 0

    # User B cannot access or delete User A's document
    assert client.get(f"/api/v1/documents/{doc_a.id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/documents/{doc_a.id}", headers=headers_b).status_code == 404

    # User B's retrieval search cannot retrieve User A's private chunks
    search_b = client.post(
        "/api/v1/retrieval/search",
        json={"query": "Confidential Project Alpha budget", "strategy": "simple", "top_k": 5},
        headers=headers_b,
    )
    assert search_b.status_code == 200
    assert search_b.json()["results"] == []
