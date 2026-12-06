# DocuEval User Guide

1. **Upload Documents**: Open **Documents** and drag-and-drop PDF, DOCX, or TXT files. Wait for status to reach `COMPLETED`.
2. **Inspect Retrieval**: Open **Retrieval Playground** to test queries across `simple`, `semantic`, `hybrid`, and `hybrid_rerank` and inspect raw Vector, BM25, RRF, and Cross-Encoder scores.
3. **Ask Questions**: Open **AI Assistant**, select a strategy and optional document filters, and ask questions. Inspect verified source cards and page numbers under each answer.
4. **Manage Evaluation Datasets**: Open **Evaluation Dataset** to create datasets, add questions, or import CSV/JSON files.
5. **Run Evaluations & Benchmarks**: Use **Evaluation Center** for single-strategy runs with regression checks, and **Benchmark Lab** to compare all four strategies and export CSV/JSON reports.
6. **Monitor & Configure**: Use **System Monitor** to verify Ollama/ChromaDB/SQLite health and **Settings** to tune chunking, models, and thresholds.
