"""Health check endpoints."""

from datetime import datetime, timezone
import shutil
import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.schemas.health import DependenciesHealthResponse, DependencyStatus, HealthResponse
from app.vectorstore.chroma_client import get_vector_store

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse)
def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/live")
def liveness_check():
    return {"status": "alive", "timestamp": datetime.now(timezone.utc).isoformat()}


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        chroma_res = get_vector_store().health_check()
        if chroma_res.get("status") != "healthy":
            raise RuntimeError("ChromaDB not ready")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service not ready: {type(exc).__name__}",
        )
    return {"status": "ready", "timestamp": datetime.now(timezone.utc).isoformat()}


@router.get("/dependencies", response_model=DependenciesHealthResponse)
def dependencies_health(db: Session = Depends(get_db)) -> DependenciesHealthResponse:
    settings = get_settings()
    deps: dict[str, DependencyStatus] = {}

    # 1. SQLite check
    try:
        db.execute(text("SELECT 1"))
        deps["sqlite"] = DependencyStatus(
            name="SQLite",
            status="healthy",
            message="Database connection active",
        )
    except Exception as exc:
        deps["sqlite"] = DependencyStatus(
            name="SQLite",
            status="unavailable",
            message=f"Database error: {type(exc).__name__}",
        )

    # 2. ChromaDB check
    try:
        vs = get_vector_store()
        chroma_res = vs.health_check()
        if chroma_res.get("status") == "healthy":
            deps["chromadb"] = DependencyStatus(
                name="ChromaDB",
                status="healthy",
                details=chroma_res.get("details"),
                message="Vector store persistent and reachable",
            )
        else:
            deps["chromadb"] = DependencyStatus(
                name="ChromaDB",
                status="unavailable",
                message=chroma_res.get("error", "ChromaDB unavailable"),
            )
    except Exception as exc:
        deps["chromadb"] = DependencyStatus(
            name="ChromaDB",
            status="unavailable",
            message=f"ChromaDB error: {type(exc).__name__}",
        )

    # 3. Ollama check
    ollama_cli = shutil.which("ollama") is not None
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", [])]
                model_installed = any(
                    m == settings.OLLAMA_MODEL or m.startswith(f"{settings.OLLAMA_MODEL}:")
                    for m in models
                )
                deps["ollama"] = DependencyStatus(
                    name="Ollama",
                    status="healthy" if model_installed else "degraded",
                    details={
                        "cli_installed": ollama_cli,
                        "configured_model": settings.OLLAMA_MODEL,
                        "model_installed": model_installed,
                        "available_models": models,
                    },
                    message=(
                        f"Ollama running with {settings.OLLAMA_MODEL}"
                        if model_installed
                        else f"Ollama running, but model '{settings.OLLAMA_MODEL}' is not pulled. Run: ollama pull {settings.OLLAMA_MODEL}"
                    ),
                )
            else:
                deps["ollama"] = DependencyStatus(
                    name="Ollama",
                    status="unavailable",
                    details={"cli_installed": ollama_cli, "configured_model": settings.OLLAMA_MODEL},
                    message=f"Ollama returned HTTP {resp.status_code}",
                )
    except Exception:
        deps["ollama"] = DependencyStatus(
            name="Ollama",
            status="unavailable",
            details={"cli_installed": ollama_cli, "configured_model": settings.OLLAMA_MODEL},
            message=f"Ollama server not reachable at {settings.OLLAMA_BASE_URL}. Start Ollama and pull {settings.OLLAMA_MODEL}.",
        )

    # 4. Embedding & Reranker configuration check
    try:
        import sentence_transformers  # noqa: F401
        deps["embeddings"] = DependencyStatus(
            name="Embedding Engine",
            status="healthy",
            details={"model": settings.EMBEDDING_MODEL, "mock": settings.USE_MOCK_EMBEDDINGS},
            message=f"SentenceTransformers ready ({settings.EMBEDDING_MODEL})",
        )
        deps["reranker"] = DependencyStatus(
            name="Cross-Encoder Reranker",
            status="healthy",
            details={"model": settings.RERANKER_MODEL},
            message=f"CrossEncoder ready ({settings.RERANKER_MODEL})",
        )
    except ImportError:
        deps["embeddings"] = DependencyStatus(
            name="Embedding Engine",
            status="unavailable",
            message="sentence-transformers package not installed",
        )
        deps["reranker"] = DependencyStatus(
            name="Cross-Encoder Reranker",
            status="unavailable",
            message="sentence-transformers package not installed",
        )

    core_healthy = (
        deps["sqlite"].status == "healthy" and deps["chromadb"].status == "healthy"
    )
    all_healthy = all(d.status == "healthy" for d in deps.values())
    overall = "healthy" if all_healthy else ("degraded" if core_healthy else "unhealthy")

    return DependenciesHealthResponse(overall_status=overall, dependencies=deps)
