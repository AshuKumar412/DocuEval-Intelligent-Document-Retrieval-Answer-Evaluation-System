# DocuEval – Enterprise RAG Evaluation Summary

Full detailed reports live in [`evaluation/reports/`](evaluation/reports/ENTERPRISE_RAG_EVALUATION.md) and machine-readable artifacts live in [`evaluation/results/`](evaluation/results/strategy_comparison.json).

## 50-Question, 4-Strategy Retrieval Results (`Top-K = 4`, Real Embeddings & CrossEncoder)

| Strategy | Chunking | Recall@4 | Precision@4 | MRR | Hit Rate@4 | NDCG@4 | Citation Verif | Avg (ms) | P95 (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `simple` | `simple` | 0.9773 | 0.2727 | 0.9545 | 1.0000 | 0.9517 | 1.0000 | 73.12 | 103.59 |
| `semantic` | `semantic` | 0.9886 | 0.5568 | 0.9773 | 1.0000 | 0.9726 | 1.0000 | 65.44 | 96.18 |
| `hybrid` | `semantic` | 0.9886 | 0.2784 | 0.9773 | 1.0000 | 0.9708 | 1.0000 | 67.44 | 78.16 |
| `hybrid_rerank` | `semantic` | 0.9886 | 0.2784 | **1.0000** | 1.0000 | **0.9876** | 1.0000 | 3713.44 | 5198.69 |

## Scalability & Live LLM Highlights

- **Live Ollama (`llama3.2:3b`, 14-question stratified CPU run, 10 completed / 4 timed out at 120s)**: `1.0000` essential fact coverage, `1.0000` unanswerable abstention rate, `90,489.38 ms` avg CPU generation latency.
- **Scalability (`100` → `1,000` documents)**: `1.086 s` (`92.08 docs/s`) → `9.182 s` (`108.91 docs/s`) ingest; `71.96 ms` → `184.60 ms` P50 query latency.
