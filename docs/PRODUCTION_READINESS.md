# DocuEval Production Readiness Checklist

| Area | Status | Notes |
|---|---|---|
| FastAPI Health / Live / Ready Probes | PASS | `/api/v1/health`, `/live`, `/ready`, `/dependencies` |
| Document Upload Security | PASS | Extension, MIME, magic-byte signature, size limit, SHA-256 dedup |
| API Security Headers & Rate Limiting | PASS | `SecurityHeadersMiddleware`, `RateLimitMiddleware` |
| SQLite WAL + Foreign Keys + Integrity | PASS | `/api/v1/monitor/integrity` non-destructive check |
| Four Retrieval Strategies | PASS | `simple`, `semantic`, `hybrid`, `hybrid_rerank` verified |
| Citation & Claim Support Verification | PASS | Backend chunk verification + `supported`/`partially_supported`/`unsupported` |
| Live Ollama Integration | BLOCKED | Ollama server not running / `llama3.2:3b` not verified on host |
| Frontend Production Build (Vite) | PASS | `vercel.json` + `.env.production.example` included |
| GitHub Actions CI/CD | PASS | `.github/workflows/evaluation.yml` with deterministic regression |
