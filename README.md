# DocuEval — Intelligent Document Retrieval & Answer Evaluation System

**Retrieve Better. Answer Reliably. Evaluate Continuously.**

DocuEval is a zero-paid-API, locally running enterprise document intelligence and RAG evaluation platform. It ingests PDF, DOCX, and TXT collections, indexes them in ChromaDB and SQLite, retrieves evidence via four independently selectable strategies, generates strictly grounded answers with local Ollama LLMs, verifies every citation against stored chunks, and benchmarks retrieval & answer quality automatically.

---

## Key Features

- **User-Focused SaaS Frontend**: Clean end-user UI across all 9 pages (`Overview`, `My Documents`, `AI Assistant`, `Retrieval Playground`, `Evaluation Center`, `Benchmark Lab`, `Dataset Manager`, `System Monitor`, `Settings`) with centralized friendly error handling and zero exposed backend/infrastructure details.
- **Authentication & User Isolation**: Email/password registration and login (`bcrypt` + signed JWT HttpOnly cookies), protected routes, and user-scoped documents, chats, evaluations, and ChromaDB retrieval.
- **Document Ingestion Pipeline**: Drag-and-drop multi-file upload (PDF, DOCX, TXT), SHA-256 duplicate detection, page-level metadata preservation, scanned PDF detection, and background processing.
- **Dual Chunking Engine**: Fixed-size overlapping chunking (`simple`) and embedding-based boundary chunking (`semantic`).
- **Four Retrieval Strategies**:
  1. **Simple Chunking + Vector Search**
  2. **Semantic Chunking + Vector Search**
  3. **Hybrid Search** (Vector + BM25 + Reciprocal Rank Fusion)
  4. **Hybrid Search + Cross-Encoder Reranking** (`cross-encoder/ms-marco-MiniLM-L-6-v2`)
- **Grounded Local LLM & Citation Verification**: Ollama integration (`llama3.2:3b` default) with strict evidence-only prompting, insufficient-evidence detection, and backend chunk verification.
- **Automated Evaluation Harness & Benchmark Lab**: Recall@1/3/5, Precision@1/3/5, MRR, Answer Correctness, Faithfulness, monotonic latency measurement, regression thresholds, and CSV/JSON report exports.
- **GitHub Actions CI/CD**: Automated unit tests and deterministic retrieval regression checks without requiring GPU or paid APIs.

---

## Technology Stack

- **Frontend**: React 18, Vite, JavaScript, Tailwind CSS, React Router, Axios, Lucide React, Recharts, React Hot Toast, Vitest.
- **Backend**: Python 3.11–3.13, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy, Pytest.
- **Document Processing**: PyMuPDF (`pymupdf`), `python-docx`, UTF-8/CP1252/Latin-1 TXT handling.
- **Embeddings & Reranking**: `sentence-transformers` (`all-MiniLM-L6-v2`, `ms-marco-MiniLM-L-6-v2`), `rank-bm25`.
- **Storage**: SQLite (metadata, datasets, runs, sessions) + ChromaDB (persistent local vector store).
- **Local LLM**: Ollama (`llama3.2:3b` or any locally pulled model).

---

## System Requirements

- **OS**: Windows 10/11 (or Linux/macOS)
- **Python**: 3.11+ (tested on 3.13.9)
- **Node.js**: 18+ (tested on v24.14.0)
- **Ollama**: Installed locally for LLM answer generation (https://ollama.com)

---

## Quick Start (Windows)

### 1. Setup Environment
```bat
scripts\setup.bat
```
Creates `backend\.venv`, installs Python & Node dependencies, initializes `.env`, creates `data\` directories, and initializes SQLite.

### 2. Install & Start Ollama Model
```bat
ollama pull llama3.2:3b
```

### 3. Check System Readiness
```bat
scripts\check-system.bat
```

### 4. Start DocuEval
```bat
scripts\start.bat
```
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **Swagger API Docs**: http://localhost:8000/docs

### 5. Stop DocuEval
```bat
scripts\stop.bat
```
Stops only the backend and frontend processes started by `start.bat` and preserves all data.

---

## Running Automated Tests

```bat
scripts\run-tests.bat
```
Or manually:
```bat
cd backend && .venv\Scripts\pytest.exe -v
cd backend && .venv\Scripts\python.exe -m app.evaluation.ci_regression
cd frontend && npm test
```

---

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Evaluation Methodology](docs/EVALUATION_METHODOLOGY.md)
- [Technical Decisions](docs/DECISIONS.md)
- [User Guide](docs/USER_GUIDE.md)
- [Production Readiness](docs/PRODUCTION_READINESS.md)
- [Security Audit](docs/SECURITY_AUDIT.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Backup & Restore](docs/BACKUP_RESTORE.md)
- [Live Test Report](docs/LIVE_TEST_REPORT.md)
- [Project Progress](docs/PROJECT_PROGRESS.md)
- [Enterprise RAG Evaluation](ENTERPRISE_RAG_EVALUATION.md)
- [Strategy Analysis](evaluation/reports/STRATEGY_ANALYSIS.md)
- [Resume Project Description](evaluation/reports/RESUME_PROJECT_DESCRIPTION.md)

---

## Limitations

- **Scanned PDFs**: Image-only PDFs without embedded text are detected and rejected with an informative message; OCR is not enabled in the default zero-dependency pipeline.
- **Automated Faithfulness/Correctness**: Local automated scoring uses dense embeddings + lexical/numeric checks rather than a paid cloud judge; human review is recommended for high-stakes audits.
- **Latency**: Local CPU inference latency with Ollama depends on machine hardware and model size.
