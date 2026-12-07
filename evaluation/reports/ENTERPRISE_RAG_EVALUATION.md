# DocuEval – Enterprise RAG Evaluation Report

> **Synthetic Corpus Notice**: All 18 benchmark documents and 50 evaluation questions are synthetic enterprise benchmark data (`SYNTHETIC ENTERPRISE BENCHMARK DATA – NOT REAL COMPANY DOCUMENTS`) created specifically for reproducible RAG evaluation.

## 1. Benchmark Scope & Dataset

- **Corpus**: 18 multi-section enterprise documents (`DOC-001` through `DOC-018`) across HR/parental leave, employee benefits, client contracts/SLAs, financial reports, and compliance policies (`backend/data/evaluation/enterprise_rag/`).
- **Questions**: 50 human-authored, schema-validated questions (`Q-001` through `Q-050`) with gold answers (`answer_key.md`, `answer_key.csv`) and graded relevance labels `0–3` (`relevance_labels.json`).
  - **Answerable**: 44 questions across 6 categories (`8` HR/parental leave, `7` benefits/leave, `8` contracts/SLAs, `8` financial reports, `7` compliance, `6` multi-document reasoning).
  - **Unanswerable**: 6 questions (`Q-045` through `Q-050`) testing hallucination resistance and abstention.
- **Models Evaluated**:
  - Embeddings: `sentence-transformers/all-MiniLM-L6-v2` (384-dim)
  - Reranker: `cross-encoder/ms-marco-MiniLM-L-6-v2`
  - Generator (sampled live run): Ollama `llama3.2:3b` (CPU)
- **Top-K**: `4`

## 2. Four-Strategy Retrieval Comparison (44 Answerable Questions, Top-K=4)

Measured from `evaluation/results/strategy_comparison.json` (`real_embeddings_and_crossencoder` mode):

| Strategy | Chunking | Chunks | Recall@4 | Precision@4 | MRR | Hit Rate@4 | NDCG@4 | Citation Verif | Avg Latency (ms) | P50 (ms) | P95 (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `simple` | `simple` | 18 | 0.9773 | 0.2727 | 0.9545 | 1.0000 | 0.9517 | 1.0000 | 73.12 | 68.34 | 103.59 |
| `semantic` | `semantic` | 82 | 0.9886 | 0.5568 | 0.9773 | 1.0000 | 0.9726 | 1.0000 | 65.44 | 61.49 | 96.18 |
| `hybrid` | `semantic` | 82 | 0.9886 | 0.2784 | 0.9773 | 1.0000 | 0.9708 | 1.0000 | 67.44 | 67.33 | 78.16 |
| `hybrid_rerank` | `semantic` | 82 | 0.9886 | 0.2784 | 1.0000 | 1.0000 | 0.9876 | 1.0000 | 3713.44 | 3312.41 | 5198.69 |

## 3. Live Ollama Answer & Abstention Evaluation (`llama3.2:3b`)

Measured from `evaluation/results/ollama_answer_evaluation.json` (14 stratified questions attempted across all 7 categories, 10 succeeded on CPU within 120s timeout, 4 timed out):

- **Status**: `PARTIAL` (10/14 completed within 120s CPU timeout)
- **Essential Fact Coverage (answerable)**: `1.0000` (100% of gold essential facts present)
- **Token F1 (answerable)**: `0.3896`
- **Context Faithfulness (heuristic)**: `0.5593`
- **Unanswerable Abstention Rate**: `1.0000` (100% abstention on completed unanswerable queries)
- **Average Generation Latency (CPU)**: `90,489.38 ms` (~90.5 s)

## 4. Scalability Summary (Mock Embeddings, Temp SQLite + ChromaDB)

Measured from `evaluation/results/scalability_results.json`:

| Corpus Size | Chunks | Ingest Time (s) | Throughput (docs/s) | Storage (MB) | Avg Query (ms) | P50 (ms) | P95 (ms) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 100 | 1.086 | 92.08 | 1.582 | 82.16 | 71.96 | 127.16 |
| 1,000 | 1,000 | 9.182 | 108.91 | 9.474 | 199.24 | 184.60 | 249.54 |

## 5. Key Takeaways

1. **Ranking Quality**: `hybrid_rerank` achieved **MRR = 1.0000** and **NDCG@4 = 0.9876**, eliminating all rank-1 misses seen in `simple` (`0.9545`), `semantic` (`0.9773`), and `hybrid` (`0.9773`).
2. **Latency-Accuracy Tradeoff**: `hybrid` without reranking achieves `0.9886` Recall@4 and `0.9773` MRR in `67.44 ms` avg (`78.16 ms` P95), whereas CPU CrossEncoder reranking adds ~`3.65 s` per query (`3,713.44 ms` avg).
3. **Detailed Reports**:
   - [Strategy Analysis](STRATEGY_ANALYSIS.md)
   - [Accuracy Analysis](ACCURACY_ANALYSIS.md)
   - [Question-Level Analysis](QUESTION_LEVEL_ANALYSIS.md)
   - [Performance Analysis](PERFORMANCE_ANALYSIS.md)
   - [Scalability Analysis](SCALABILITY_ANALYSIS.md)
   - [Test Execution Report](TEST_EXECUTION_REPORT.md)
   - [Resume Project Description](RESUME_PROJECT_DESCRIPTION.md)
