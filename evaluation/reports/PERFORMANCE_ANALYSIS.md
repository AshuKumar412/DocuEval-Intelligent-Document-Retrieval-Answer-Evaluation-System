# Performance & Latency Analysis

## 1. Retrieval Latency Distribution (50 Queries per Strategy)

Measured from `evaluation/results/strategy_comparison.json` on Windows 11 CPU:

| Strategy | Avg Latency (ms) | P50 Latency (ms) | P95 Latency (ms) | Relative Speed vs `semantic` |
|---|---:|---:|---:|---:|
| `semantic` | **65.44** | **61.49** | 96.18 | 1.00x (baseline) |
| `hybrid` | 67.44 | 67.33 | **78.16** | 1.03x |
| `simple` | 73.12 | 68.34 | 103.59 | 1.12x |
| `hybrid_rerank` | 3,713.44 | 3,312.41 | 5,198.69 | 56.75x |

## 2. Bottleneck Breakdown

1. **Bi-Encoder + ChromaDB + BM25 (`65–73 ms`)**:
   - Query embedding (`all-MiniLM-L6-v2`), ChromaDB cosine lookup, and BM25 lexical scoring + RRF fusion all complete in **under 105 ms at P95**.
   - `hybrid` had the tightest tail latency (`78.16 ms` P95).
2. **CrossEncoder Reranking (`~3.65 s` overhead)**:
   - Running `cross-encoder/ms-marco-MiniLM-L-6-v2` on CPU across candidate pairs accounts for ~98% of `hybrid_rerank` latency (`3,713.44 ms` avg, `5,198.69 ms` P95).
   - **Optimization Path**: GPU acceleration, ONNX/INT8 quantization, or reducing rerank candidate pool size (`rerank_top_n`) can reduce reranking latency by 5–20x while preserving `MRR = 1.0000`.
3. **LLM Generation (`llama3.2:3b` on CPU)**:
   - Mean generation time for completed queries was `90,489.38 ms` (~90.5 s), with 4 of 14 queries hitting the 120 s timeout. Retrieval accounts for `<4%` of total end-to-end RAG latency when CPU LLM generation is enabled.
