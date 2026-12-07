# Enterprise RAG Strategy Comparison (50 Questions, Top-K=4)

- **Generated At**: 2026-12-07T03:12:25.788489+00:00
- **Evaluation Mode**: `real_embeddings_and_crossencoder`
- **Embedding Model**: `sentence-transformers/all-MiniLM-L6-v2`
- **Reranker Model**: `cross-encoder/ms-marco-MiniLM-L-6-v2`

| Strategy | Chunking | Recall@4 | Precision@4 | MRR | Hit Rate@4 | NDCG@4 | Citation Verif | Unans. Gate | Avg (ms) | P95 (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `simple` | simple | 0.9773 | 0.2727 | 0.9545 | 1.0000 | 0.9517 | 1.0000 | 0.1667 | 73.12 | 103.59 |
| `semantic` | semantic | 0.9886 | 0.5568 | 0.9773 | 1.0000 | 0.9726 | 1.0000 | 0.0000 | 65.44 | 96.18 |
| `hybrid` | semantic | 0.9886 | 0.2784 | 0.9773 | 1.0000 | 0.9708 | 1.0000 | 0.0000 | 67.44 | 78.16 |
| `hybrid_rerank` | semantic | 0.9886 | 0.2784 | 1.0000 | 1.0000 | 0.9876 | 1.0000 | 0.0000 | 3713.44 | 5198.69 |
