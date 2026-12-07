# Scalability & Indexing Benchmark Analysis

Measured using `backend/app/evaluation/scalability_benchmark.py` (`evaluation/results/scalability_results.json`) with deterministic mock embeddings (`USE_MOCK_EMBEDDINGS=true`) to isolate SQLite + ChromaDB + BM25 + retrieval scaling behavior.

## 1. Measured Scaling Results

| Document Count | Chunks | Total Ingest Time (s) | Throughput (docs/s) | Storage Footprint (MB) | Avg Query Latency (ms) | P50 Query Latency (ms) | P95 Query Latency (ms) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 100 | 1.086 | 92.08 | 1.582 | 82.16 | 71.96 | 127.16 |
| 1,000 | 1,000 | 9.182 | 108.91 | 9.474 | 199.24 | 184.60 | 249.54 |

## 2. Scaling Observations & Bottlenecks

1. **Near-Linear Ingestion Throughput**: Increasing corpus size 10x (100 → 1,000 documents) scaled ingestion time by `8.45x` (`1.086 s` → `9.182 s`), actually improving batch throughput from `92.08 docs/s` to `108.91 docs/s` due to amortized batch upserts (`100` chunks/batch).
2. **Storage Growth**: Combined SQLite + ChromaDB disk footprint grew `5.99x` (`1.582 MB` → `9.474 MB`) for a 10x document increase (`~9.5 KB/chunk` including vector index overhead).
3. **Query Latency Scaling (BM25 + Vector)**: A 10x corpus increase raised `hybrid_rerank` (mock reranker) P50 query latency by `2.57x` (`71.96 ms` → `184.60 ms`) and P95 by `1.96x` (`127.16 ms` → `249.54 ms`). The primary growth factor is in-memory BM25 tokenization over `DocumentChunk` rows fetched from SQLite on each query.
4. **Path to 10,000+ Documents**:
   - Persist a pre-tokenized BM25 index or use SQLite FTS5 instead of rebuilding BM25 per query.
   - Note: `10,000` and `100,000` document runs were **not executed** in this benchmark and are intentionally not claimed.
