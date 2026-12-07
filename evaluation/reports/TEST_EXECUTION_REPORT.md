# Test & Benchmark Execution Report

## 1. Benchmark Suite Execution Summary

| Check / Suite | Mode | Scope | Result |
|---|---|---|---|
| Dataset Generator (`generate_enterprise_dataset.py`) | Deterministic | 18 synthetic docs, 50 questions, gold keys, relevance labels | **PASS** |
| Benchmark Validator (`benchmark_validator.py`) | Strict schema | 50 questions, unique IDs, category counts, answerable/unanswerable | **PASS** |
| Enterprise 4-Strategy Benchmark (`enterprise_benchmark.py`) | Real `all-MiniLM-L6-v2` + `ms-marco-MiniLM-L-6-v2` | 50 questions × 4 strategies (`top_k=4`) | **PASS** (`hybrid_rerank` MRR `1.0000`, NDCG@4 `0.9876`) |
| Live Ollama Answer Evaluation (`--with-ollama --ollama-limit 14`) | Real `llama3.2:3b` on CPU | 14 stratified questions (2 per category) | **PARTIAL** (10/14 succeeded: fact coverage `1.0000`, abstention `1.0000`; 4 timed out at 120s CPU limit) |
| Scalability Benchmark (`scalability_benchmark.py`) | Mock embeddings + real SQLite/ChromaDB/BM25 | 100 and 1,000 documents (20 queries each) | **PASS** (`1.086 s` / `9.182 s` ingest; `184.60 ms` P50 at 1,000 docs) |

## 2. Reproducibility Commands

```bash
# 1. Validate 50-question dataset
cd backend
python -m app.evaluation.benchmark_validator

# 2. Run 4-strategy enterprise benchmark (CI deterministic mock mode)
USE_MOCK_EMBEDDINGS=true python -m app.evaluation.enterprise_benchmark --mock --enforce-thresholds

# 3. Run 4-strategy enterprise benchmark (local real models + Ollama)
USE_MOCK_EMBEDDINGS=false python -m app.evaluation.enterprise_benchmark --with-ollama --ollama-limit 14

# 4. Run scalability benchmark (100 and 1,000 documents)
USE_MOCK_EMBEDDINGS=true python -m app.evaluation.scalability_benchmark --counts 100 1000
```
