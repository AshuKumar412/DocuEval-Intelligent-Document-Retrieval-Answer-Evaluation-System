# Resume & Interview Project Description – DocuEval

## Resume-Ready Summary

**DocuEval — Enterprise RAG Document Intelligence & Automated Evaluation System**  
*Python, FastAPI, React, Vite, SQLite, ChromaDB, Sentence Transformers, CrossEncoder, BM25, Ollama, GitHub Actions*

- Engineered an end-to-end Retrieval-Augmented Generation (RAG) platform supporting multi-format document ingestion (PDF, DOCX, TXT), fixed and semantic chunking, persistent ChromaDB vector indexing, and grounded citation verification.
- Implemented and benchmarked 4 retrieval architectures (`simple`, `semantic`, `hybrid` with Reciprocal Rank Fusion, and `hybrid_rerank` with `ms-marco-MiniLM-L-6-v2` CrossEncoder) across an 18-document, 50-question human-verified enterprise benchmark (`44` answerable + `6` unanswerable queries).
- Improved ranking quality from **0.9545 MRR / 0.9517 NDCG@4** (`simple`) to **1.0000 MRR / 0.9876 NDCG@4** and **0.9886 Recall@4** (`hybrid_rerank`), resolving versioned policy conflicts (e.g., archived v1.0 vs. current v2.0 policies).
- Validated grounded answer generation with local Ollama (`llama3.2:3b`), achieving **100% essential fact coverage** and **100% unanswerable abstention** on completed queries, alongside **100% citation verification** against SQLite chunk records.
- Built a scalability benchmark (100 → 1,000 documents, `108.91 docs/s` ingest, `184.60 ms` P50 query latency) and automated GitHub Actions CI regression gates enforcing dataset integrity and minimum retrieval thresholds.

## Interview Talking Points

1. **Why Hybrid + CrossEncoder Reranking?** Bi-encoders (`all-MiniLM-L6-v2`) and BM25 occasionally rank outdated policy versions (`DOC-001` v1.0) above current ones (`DOC-002` v2.0) due to shared vocabulary. CrossEncoder joint query-document attention eliminated rank-1 misses (`MRR: 0.9545 → 1.0000`).
2. **Latency vs. Accuracy Tradeoff**: `hybrid` runs in `67.44 ms` avg (`78.16 ms` P95), while CPU CrossEncoder adds ~`3.65 s` (`3,713.44 ms` avg). In production, we can expose `hybrid` for interactive search and `hybrid_rerank` for high-stakes compliance/audit queries (or accelerate reranking on GPU/ONNX).
3. **Hallucination & Unanswerable Defense**: Observed that keyword-overlap sufficiency checks alone pass unanswerable queries containing domain keywords, whereas `hybrid_rerank` produces a clear negative logit separation (`-6.4402` avg on unanswerable queries) and the LLM grounding prompt achieved `100%` abstention on completed unanswerable tests.
