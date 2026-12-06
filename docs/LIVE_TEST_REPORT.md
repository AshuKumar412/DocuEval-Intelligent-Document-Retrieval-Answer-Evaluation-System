# DocuEval Live & Automated Test Report

**Date**: 2026-12-06  
**Environment**: Windows 11 (`Windows-11-10.0.26300-SP0`, 8 CPUs), Python 3.13.9, Node.js v24.14.0

## Summary

| Check | Status | Details |
|---|---|---|
| Backend Pytest Suite | PASS | 16 passed, 1 skipped (live Ollama test skipped) |
| Frontend Vitest Suite | PASS | 2 passed (`App.test.jsx`) |
| Frontend Production Build | PASS | `vite build` succeeded (`dist/` generated) |
| Deterministic CI Regression | PASS | `Recall@5 = 1.0`, `MRR = 1.0` |
| Live Ollama Integration | BLOCKED | Ollama server not running at `http://localhost:11434` |
| Security & Integrity Tests | PASS | Magic-byte checks, headers, `/live`, `/ready`, `check_storage_integrity` |

## Measured Pipeline Timings (`perf_benchmark`, `USE_MOCK_EMBEDDINGS=true`)
- 5-page PDF extraction: `17.68 ms`
- DOCX extraction: `32.54 ms`
- Simple chunking: `0.04 ms`
- Semantic chunking: `0.98 ms`
- Full ingestion pipeline (SQLite + ChromaDB): `312.17 ms`
- Retrieval latencies: `simple` `4.85 ms`, `semantic` `4.24 ms`, `hybrid` `7.79 ms`, `hybrid_rerank` `6.00 ms`
