"""Shared Pytest fixtures using isolated temporary SQLite and ChromaDB."""

import os
import tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

# Isolate all storage paths and force deterministic mock embeddings for unit/CI tests
_TEST_ROOT = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
_TEST_ROOT_PATH = Path(_TEST_ROOT.name)
for _sub in ("uploads", "processed", "chroma_db", "reports", "evaluation"):
    (_TEST_ROOT_PATH / _sub).mkdir(parents=True, exist_ok=True)

os.environ.setdefault("USE_MOCK_EMBEDDINGS", "true")
os.environ["DATA_DIR"] = str(_TEST_ROOT_PATH)
os.environ["UPLOAD_DIR"] = str(_TEST_ROOT_PATH / "uploads")
os.environ["PROCESSED_DIR"] = str(_TEST_ROOT_PATH / "processed")
os.environ["CHROMA_DB_DIR"] = str(_TEST_ROOT_PATH / "chroma_db")
os.environ["REPORTS_DIR"] = str(_TEST_ROOT_PATH / "reports")
os.environ["EVALUATION_DIR"] = str(_TEST_ROOT_PATH / "evaluation")
os.environ["SQLITE_DB_PATH"] = str(_TEST_ROOT_PATH / "test_app.db")

from app.core.config import get_settings  # noqa: E402
get_settings.cache_clear()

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
