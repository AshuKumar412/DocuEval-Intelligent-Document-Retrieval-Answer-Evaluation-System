# Evaluation Methodology

## 1. Retrieval Metrics

Given a query and top-$K$ retrieved chunks:

- **Recall@K**: Number of relevant chunks retrieved in top $K$ divided by total relevant items for the query (capped at 1.0).
- **Precision@K**: Number of relevant chunks retrieved in top $K$ divided by $K$.
- **Mean Reciprocal Rank (MRR)**: Average of $1 / \text{rank}_i$ across all queries, where $\text{rank}_i$ is the 1-based position of the first relevant chunk (0 if none retrieved).

Relevance matches by explicit `relevant_chunk_ids` when provided, or by `expected_sources` (and `expected_pages` / `reference_text` when specified).

## 2. Answer Quality Metrics

- **Answer Correctness** (Automated): Weighted combination of dense embedding cosine similarity (0.60), token F1 (0.25), and numeric/figure consistency (0.15) between generated and reference answers.
- **Faithfulness** (Automated): Claim-level verification splitting the generated answer into sentences and scoring each sentence against retrieved context chunks using semantic similarity (0.65) and lexical grounding (0.35).

## 3. Regression Thresholds

Configured in `baseline_thresholds.json` and `.env`:
- `MIN_RECALL_AT_5=0.75`
- `MIN_MRR=0.60`
- `MIN_FAITHFULNESS=0.70`

Empty datasets are skipped rather than producing false failures. Baselines are version-controlled and never updated silently.
