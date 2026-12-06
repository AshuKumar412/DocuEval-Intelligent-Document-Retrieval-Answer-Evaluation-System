# DocuEval Architecture

## High-Level System Flow

```mermaid
flowchart LR
    U[User / React UI] -->|REST API /api/v1| API[FastAPI Backend]
    API --> ING[Ingestion & Extraction]
    ING --> CHK[Simple & Semantic Chunking]
    CHK --> EMB[SentenceTransformers Embedder]
    EMB --> CHROMA[(ChromaDB Vectors)]
    CHK --> SQL[(SQLite Metadata)]

    U -->|Question| RET[4-Strategy Retrieval Engine]
    RET --> CHROMA
    RET --> BM25[BM25 Keyword Index]
    RET --> RR[Cross-Encoder Reranker]
    RET --> CIT[Citation Verifier]
    RET --> LLM[Ollama Local LLM]
    LLM --> CIT
    CIT --> U

    EVAL[Evaluation & Benchmark Engine] --> RET
    EVAL --> LLM
    EVAL --> SQL
```

## Backend Modules

1. **API Layer (`backend/app/api/v1/`)**: Versioned REST endpoints for health, documents, retrieval, chat, evaluation, benchmark, reports, monitor, and settings.
2. **Core (`backend/app/core/`)**: Centralized Pydantic `Settings` (`config.py`) and structured logging (`logging.py`).
3. **Database (`backend/app/database/`, `backend/app/models/`)**: SQLAlchemy ORM with 12 relational tables (`documents`, `document_chunks`, `chat_sessions`, `chat_messages`, `evaluation_datasets`, `evaluation_questions`, `evaluation_runs`, `evaluation_results`, `benchmark_runs`, `benchmark_results`, `application_settings`, `system_events`).
4. **Extraction (`backend/app/extraction/`)**: PyMuPDF (page-preserving PDF), `python-docx` (paragraphs & tables), and multi-encoding TXT extraction.
5. **Chunking (`backend/app/chunking/`)**: Fixed-size overlapping (`simple`) and sentence-embedding boundary (`semantic`) chunkers.
6. **Embeddings & Vector Store (`backend/app/embeddings/`, `backend/app/vectorstore/`)**: `SentenceTransformer` embeddings stored in separate persistent ChromaDB collections (`docueval_simple`, `docueval_semantic`).
7. **Retrieval & Reranking (`backend/app/retrieval/`, `backend/app/reranking/`)**: Vector search, BM25 (`rank-bm25`), Reciprocal Rank Fusion (`RRF`), and `CrossEncoder` reranking.
8. **LLM & Citations (`backend/app/llm/`, `backend/app/citations/`)**: Grounded Ollama client + strict backend citation verification and evidence sufficiency checks.
9. **Evaluation & Benchmark (`backend/app/evaluation/`, `backend/app/benchmark/`, `backend/app/reports/`)**: Retrieval/answer metrics, regression checking, 4-strategy comparison, and CSV/JSON exports.
