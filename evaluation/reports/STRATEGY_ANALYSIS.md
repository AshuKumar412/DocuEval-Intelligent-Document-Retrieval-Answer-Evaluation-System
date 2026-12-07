# Strategy Comparison Analysis

This report compares DocuEval's four retrieval strategies across the 50-question enterprise benchmark (`top_k=4`, `all-MiniLM-L6-v2` + `ms-marco-MiniLM-L-6-v2`).

## 1. Quantitative Comparison

| Metric | `simple` | `semantic` | `hybrid` | `hybrid_rerank` | Winner |
|---|---:|---:|---:|---:|---|
| Chunking Strategy | Fixed (`1000` chars / `150` overlap) | Semantic (`0.65` sim / `1800` max) | Semantic | Semantic | — |
| Total Chunks Indexed | 18 | 82 | 82 | 82 | — |
| Recall@4 | 0.9773 | 0.9886 | 0.9886 | 0.9886 | `semantic` / `hybrid` / `hybrid_rerank` |
| Precision@4 | 0.2727 | 0.5568 | 0.2784 | 0.2784 | `semantic` |
| MRR | 0.9545 | 0.9773 | 0.9773 | **1.0000** | `hybrid_rerank` |
| Hit Rate@4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | Tie |
| NDCG@4 | 0.9517 | 0.9726 | 0.9708 | **0.9876** | `hybrid_rerank` |
| Avg Latency (ms) | 73.12 | **65.44** | 67.44 | 3713.44 | `semantic` |
| P95 Latency (ms) | 103.59 | 96.18 | **78.16** | 5198.69 | `hybrid` |

## 2. Architectural Observations

1. **Simple vs. Semantic Chunking**: Because the 18 enterprise documents are ~1,200–1,800 characters each, `simple_chunk_pages` (`chunk_size=1000`) produced 18 whole-document chunks (1 per doc), limiting `Precision@4` to `0.2727` (`~1/4` relevant chunk per query) and causing 2 rank-1 misses (`MRR = 0.9545`) when outdated v1.0/sibling documents ranked above current v2.0 documents. Semantic chunking split the corpus into 82 topical chunks, lifting `Recall@4` from `0.9773` to `0.9886` and `Precision@4` to `0.5568`.
2. **Why `hybrid_rerank` Achieved MRR = 1.0000**: In `HR and parental leave policies`, `DOC-001` (Archived v1.0, 2024) and `DOC-002` (Current v2.0, 2026) share high lexical and embedding overlap. Bi-encoder `semantic` and RRF `hybrid` occasionally placed `DOC-001` at rank 1 (`MRR = 0.9375` / `0.875` in that category). CrossEncoder (`ms-marco-MiniLM-L-6-v2`) jointly attends to query terms like *"current 2026 policy"* and document text, pushing `DOC-002` to rank 1 on **100% of queries** (`MRR = 1.0000`, `NDCG@4 = 0.9876`).
3. **Why `semantic` Had Higher `Precision@4` (`0.5568`) Than `hybrid` (`0.2784`)**: Pure semantic search retrieved multiple relevant chunks from the same target document inside top-4, whereas RRF (`hybrid`) blended BM25 candidates from other documents into slots 2–4. While slot 1 stayed accurate, extra cross-document candidates lowered `Precision@4` without hurting `Recall@4`.
4. **Recommendation**:
   - **High-accuracy / compliance workflows**: Use `hybrid_rerank` (MRR `1.0000`, NDCG@4 `0.9876`), ideally on GPU or with smaller candidate pool (`top_k * 3`) to cut CPU latency.
   - **Low-latency interactive search**: Use `hybrid` (`67.44 ms` avg, `78.16 ms` P95) or `semantic` (`65.44 ms` avg).
