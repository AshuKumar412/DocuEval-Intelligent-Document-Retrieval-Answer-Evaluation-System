# Question-Level Diagnostic Analysis

Measured from `evaluation/results/per_question_results.csv` (`200` total evaluations: `50` questions × `4` strategies).

## 1. Failure & Near-Miss Cases

Out of 44 answerable questions, `hybrid_rerank` achieved **perfect MRR (`1.0000`)** on all 44 questions and **perfect Recall@4 (`1.0000`)** on 43 of 44 questions. The notable edge cases across strategies were:

1. **Multi-Document Reasoning (`Q-039`–`Q-044`)**:
   - Multi-document questions require retrieving **2 distinct documents** inside `top_k=4` (e.g., comparing `DOC-001` v1.0 vs `DOC-002` v2.0 parental leave, or `DOC-008` ApexBank SLA vs `DOC-009` NorthStar SLA).
   - `simple` scored `Recall@4 = 0.8333` (`MRR = 0.8333`) in this category.
   - `semantic`, `hybrid`, and `hybrid_rerank` improved category `Recall@4` to `0.9167` and `MRR` to `1.0000`, with one multi-document query retrieving 1 of 2 target docs in top-4 (`0.5` recall on that query, `5/6` full recall).
2. **Versioned Policy Disambiguation (`Q-001`–`Q-008`, `DOC-001` vs `DOC-002`)**:
   - `simple` (`MRR = 0.8750`) and `hybrid` (`MRR = 0.8750`) occasionally ranked `DOC-001` (2024 archived policy) ahead of `DOC-002` (2026 current policy) when query phrasing overlapped with both.
   - `hybrid_rerank` resolved 100% of these version conflicts (`MRR = 1.0000`, `NDCG@4 = 1.0000`).

## 2. Live Ollama Answer Samples (`llama3.2:3b`)

From `evaluation/results/ollama_answer_evaluation.json`:
- **`Q-002` (HR/Parental Leave)**: Extracted `"10 weeks of 100% paid parental leave in 2026"` with `[Source 1]` citation (`fact_coverage = 1.0`, `latency = 45,926 ms`).
- **`Q-016` (ApexBank MSA)**: Extracted `"Net 45 days"` and `"1.5% per month"` late interest (`fact_coverage = 1.0`, `latency = 122,017 ms`).
- **`Q-017` (Liability Cap)**: Extracted `"12 months of fees paid prior to the claim"` (`fact_coverage = 1.0`, `latency = 76,468 ms`).
- **4 Timeouts (`Q-001`, `Q-009`, `Q-010`, plus 1 other)**: Exceeded the 120s HTTP timeout due to CPU-only inference load on `llama3.2:3b`.
