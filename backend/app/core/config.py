"""Centralized application configuration using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
import secrets
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


# Project root is two levels up from backend/app/core/config.py -> backend -> DocuEval
PROJECT_ROOT = Path(__file__).resolve().parents[3]
_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(32)


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "DocuEval"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Storage Paths
    DATA_DIR: str = "data"
    UPLOAD_DIR: str = "data/uploads"
    PROCESSED_DIR: str = "data/processed"
    CHROMA_DB_DIR: str = "data/chroma_db"
    REPORTS_DIR: str = "data/reports"
    EVALUATION_DIR: str = "data/evaluation"
    SQLITE_DB_PATH: str = "data/docueval.db"

    # Upload Limits & Security
    MAX_UPLOAD_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: str = "pdf,docx,txt"
    RATE_LIMIT_PER_MINUTE: int = 120

    # Authentication & JWT
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

    @property
    def effective_jwt_secret(self) -> str:
        if self.JWT_SECRET_KEY and len(self.JWT_SECRET_KEY.strip()) >= 16:
            return self.JWT_SECRET_KEY.strip()
        if self.APP_ENV == "production":
            raise RuntimeError("JWT_SECRET_KEY must be set to a strong secret (>=16 chars) in production.")
        return _EPHEMERAL_DEV_SECRET

    # Chunking Defaults
    DEFAULT_CHUNK_SIZE: int = 1000
    DEFAULT_CHUNK_OVERLAP: int = 150
    SEMANTIC_SIMILARITY_THRESHOLD: float = 0.65
    SEMANTIC_MAX_CHUNK_SIZE: int = 1800

    # Embedding & Reranking Models
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    USE_MOCK_EMBEDDINGS: bool = False

    # Retrieval Defaults
    DEFAULT_RETRIEVAL_STRATEGY: str = "hybrid_rerank"
    DEFAULT_TOP_K: int = 5
    SIMILARITY_THRESHOLD: float = 0.25
    RRF_K: int = 60
    VECTOR_WEIGHT: float = 0.5
    BM25_WEIGHT: float = 0.5

    # Ollama Local LLM
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"
    OLLAMA_TIMEOUT_SECONDS: int = 120
    OLLAMA_TEMPERATURE: float = 0.1
    OLLAMA_MAX_TOKENS: int = 1024

    # Evaluation Regression Thresholds
    MIN_RECALL_AT_5: float = 0.75
    MIN_MRR: float = 0.60
    MIN_FAITHFULNESS: float = 0.70

    def resolve_path(self, path_str: str) -> Path:
        p = Path(path_str)
        if p.is_absolute():
            return p
        return (PROJECT_ROOT / p).resolve()

    @property
    def upload_path(self) -> Path:
        return self.resolve_path(self.UPLOAD_DIR)

    @property
    def processed_path(self) -> Path:
        return self.resolve_path(self.PROCESSED_DIR)

    @property
    def chroma_path(self) -> Path:
        return self.resolve_path(self.CHROMA_DB_DIR)

    @property
    def reports_path(self) -> Path:
        return self.resolve_path(self.REPORTS_DIR)

    @property
    def evaluation_path(self) -> Path:
        return self.resolve_path(self.EVALUATION_DIR)

    @property
    def sqlite_path(self) -> Path:
        return self.resolve_path(self.SQLITE_DB_PATH)

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def allowed_extensions_list(self) -> List[str]:
        return [ext.strip().lower().lstrip(".") for ext in self.ALLOWED_EXTENSIONS.split(",") if ext.strip()]

    def ensure_directories(self) -> None:
        for d in [
            self.resolve_path(self.DATA_DIR),
            self.upload_path,
            self.processed_path,
            self.chroma_path,
            self.reports_path,
            self.evaluation_path,
            self.sqlite_path.parent,
        ]:
            d.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
