"""Shared Pytest fixtures using temporary SQLite and ChromaDB."""

import os
import tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

# Ensure mock embeddings can be toggled in unit tests without requiring GPU/network
os.environ.setdefault("USE_MOCK_EMBEDDINGS", "true")

from app.database.session import Base, get_db, get_engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.vectorstore.chroma_client import ChromaVectorStore  # noqa: E402


@pytest.fixture()
def temp_dirs():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp = Path(tmpdir)
        (tmp / "uploads").mkdir()
        (tmp / "processed").mkdir()
        (tmp / "chroma_db").mkdir()
        (tmp / "reports").mkdir()
        yield tmp


@pytest.fixture()
def test_db_session(temp_dirs):
    db_path = temp_dirs / "test_docueval.db"
    engine = get_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()


@pytest.fixture()
def test_vector_store(temp_dirs):
    return ChromaVectorStore(persist_directory=str(temp_dirs / "chroma_db"))


@pytest.fixture()
def client(test_db_session):
    app = create_app()

    def override_get_db():
        try:
            yield test_db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
