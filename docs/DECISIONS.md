# Technical Decisions

1. **Separate ChromaDB Collections per Chunking Strategy**: `docueval_simple` and `docueval_semantic` prevent mixing incompatible chunking granularities during vector search while allowing clean document-level deletion across both.
2. **SQLite WAL Mode + Foreign Keys**: Enables concurrent background ingestion reads/writes without locking errors and guarantees cascading cleanup of `document_chunks` on document deletion.
3. **Zero-Paid-API Local Stack**: SentenceTransformers + CrossEncoder + BM25 + ChromaDB + SQLite + Ollama ensures zero external API keys or cloud dependencies.
4. **Deterministic Mock Embedding Mode (`USE_MOCK_EMBEDDINGS=true`)**: Enables fast, reproducible unit tests and GitHub Actions CI regression checks without downloading HuggingFace weights or running Ollama in CI.
5. **No Arbitrary Overall Benchmark Winner**: Benchmark Lab identifies the winning strategy separately per metric (Recall, Precision, MRR, Correctness, Faithfulness, Latency) so users make informed tradeoffs.
