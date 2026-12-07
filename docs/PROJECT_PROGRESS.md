# DocuEval – Project Progress

## Current Phase
Phase 12 – Authentication, Production Hardening, Cloud Config & Verification (Completed locally)

## Completed Tasks
- **Authentication & User Isolation**: Implemented email/password Register & Login (`bcrypt` + HS256 JWT + HttpOnly cookie + in-memory Bearer fallback), `ProtectedRoute` / `PublicOnlyRoute`, Logout, non-destructive SQLite `user_id` migration, and strict user-scoped document/chat/retrieval/evaluation/benchmark/report isolation.
- **Deployment & Infrastructure Configs**: Created `backend/Dockerfile`, `backend/.dockerignore`, `backend/requirements-prod.txt`, `docker-compose.yml`, `nginx/docueval.conf`, `frontend/vercel.json`, `.env.production.example`, `scripts/deploy-ec2.sh`, `scripts/backup-prod.sh`.
- **Documentation**: Created/updated `PHASE_12_DEPLOYMENT_PLAN.md` (with INR cost analysis), `CLOUD_ARCHITECTURE.md`, `PRODUCTION_ENVIRONMENT.md`, `DEPLOYMENT_GUIDE.md`, `BACKUP_RESTORE.md`, `SECURITY_AUDIT.md`, `README.md`.

- **User-Focused Frontend Cleanup**: Removed all backend/developer/infrastructure terminology (`SQLite`, `ChromaDB`, `Ollama`, `BM25`, `RRF`, `Cross-Encoder`, `localhost`, `chunks`, internal event logs) from user-facing UI; added centralized `formatUserError()` in `frontend/src/utils/errors.js`; redesigned `SystemMonitorPage.jsx` and `SettingsPage.jsx` for end users.

## Test Results
- **Backend Pytest**: 18 passed, 1 skipped (full suite); live Ollama test passed separately.
- **Frontend Vitest**: 3 passed (`App.test.jsx`); `vite build` succeeded with zero dev/backend leaks in the production bundle.
- **CI Regression (`ci_regression`)**: PASSED (`Recall@5 = 1.0`, `MRR = 1.0`).


## Phase 13 – Enterprise 50-Question RAG Benchmark & Evaluation Suite
- Generated 18 synthetic enterprise documents (`DOC-001`–`DOC-018`) and 50 schema-validated benchmark questions (`44` answerable across 6 categories + `6` unanswerable) with gold answer keys and graded relevance labels (`0–3`).
- Evaluated all 4 retrieval strategies (`simple`, `semantic`, `hybrid`, `hybrid_rerank`) at `top_k=4` with real `all-MiniLM-L6-v2` embeddings and `ms-marco-MiniLM-L-6-v2` CrossEncoder (`hybrid_rerank`: `Recall@4 = 0.9886`, `MRR = 1.0000`, `NDCG@4 = 0.9876`).
- Measured live Ollama (`llama3.2:3b`) answer generation on 14 stratified queries (`10` completed / `4` CPU timeouts at 120s: `1.0000` essential fact coverage, `1.0000` unanswerable abstention rate).
- Measured scalability across 100 and 1,000 synthetic documents (`1.086 s` / `9.182 s` ingest; `71.96 ms` / `184.60 ms` P50 query latency).
