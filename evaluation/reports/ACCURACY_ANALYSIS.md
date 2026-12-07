# Accuracy, Category Breakdown & Unanswerable Analysis

## 1. Category-Level Performance (`hybrid_rerank` vs `simple`)

Measured from `evaluation/results/category_breakdown.csv`:

| Category | Questions | `simple` Recall@4 | `simple` MRR | `hybrid_rerank` Recall@4 | `hybrid_rerank` MRR | `hybrid_rerank` NDCG@4 |
|---|---:|---:|---:|---:|---:|---:|
| Client contracts and SLAs | 8 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| Compliance and internal policies | 7 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| Employee benefits and leave | 7 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| Financial and annual reports | 8 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| HR and parental leave policies | 8 | 1.0000 | 0.8750 | 1.0000 | **1.0000** | **1.0000** |
| Multi-document reasoning | 6 | 0.8333 | 0.8333 | **0.9167** | **1.0000** | **0.9087** |

## 2. Citation Verification & Page-Level Observations

- **Citation Verification Rate**: `1.0000` across all 4 strategies (100% of returned citations map cleanly to verified `Document` and `DocumentChunk` records in SQLite).
- **Document Hit Rate**: `1.0000` across all 4 strategies.
- **Page Hit Rate (`0.0` in TXT mode)**: The benchmark corpus consists of `.txt` files. DocuEval's plain-text extractor (`extract_document(..., "txt")`) assigns `page_number = 1` to plain-text files, whereas `questions.json` records logical `[PAGE 2]` section numbers from the synthetic document text. Converting the corpus to `.pdf`/`.docx` or parsing `[PAGE N]` markers in `.txt` extraction is an identified improvement for page-level citation evaluation.

## 3. Unanswerable Questions & Hallucination Resistance (`Q-045`–`Q-050`)

Six benchmark questions intentionally ask about facts absent from the 18 documents (e.g., *2027 CEO compensation*, *cryptocurrency payroll option*, *ApexBank 2027 renewal discount*).

| Strategy | Total Unanswerable | Pre-LLM Gate Rate | Avg Top Score |
|---|---:|---:|---:|
| `simple` | 6 | 0.1667 (1/6) | `0.3878` |
| `semantic` | 6 | 0.0000 (0/6) | `0.4499` |
| `hybrid` | 6 | 0.0000 (0/6) | `0.0161` |
| `hybrid_rerank` | 6 | 0.0000 (0/6) | **`-6.4402`** |

**Key Engineering Finding**:
- `assess_evidence_sufficiency` currently gates using keyword overlap + `0.25` vector similarity, so unanswerable queries that share enterprise keywords (e.g., *"ApexBank"*, *"parental leave"*) still pass to the LLM (`0%` pre-LLM gate for `semantic`/`hybrid`/`hybrid_rerank`).
- However, two safety layers held:
  1. **CrossEncoder Score Separation**: `hybrid_rerank` assigned a strongly negative mean logit (`-6.4402`) to unanswerable queries, providing a clean signal for a future CrossEncoder score threshold gate (e.g., reject when `rerank_score < -2.0`).
  2. **LLM Grounding Prompt**: In the live Ollama `llama3.2:3b` run, completed unanswerable queries achieved **100% abstention (`1.0000`)** without fabricating answers.
