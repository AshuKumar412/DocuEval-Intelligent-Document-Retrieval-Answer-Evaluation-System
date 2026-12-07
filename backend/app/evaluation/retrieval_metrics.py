"""Information retrieval metrics for enterprise RAG evaluation."""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Sequence


def _dedupe_preserve_order(items: Iterable[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def recall_at_k(retrieved_doc_ids: Sequence[str], relevant_doc_ids: Sequence[str], k: int = 4) -> float:
    """Fraction of unique relevant documents retrieved within top-k unique documents."""
    if not relevant_doc_ids:
        return 0.0
    rel_set = set(relevant_doc_ids)
    top_docs = set(_dedupe_preserve_order(retrieved_doc_ids)[:k])
    return len(top_docs & rel_set) / len(rel_set)


def precision_at_k(retrieved_doc_ids: Sequence[str], relevant_doc_ids: Sequence[str], k: int = 4) -> float:
    """Fraction of top-k retrieved chunks/positions belonging to relevant documents."""
    top_k = list(retrieved_doc_ids)[:k]
    if not top_k:
        return 0.0
    rel_set = set(relevant_doc_ids)
    hits = sum(1 for doc_id in top_k if doc_id in rel_set)
    return hits / len(top_k)


def hit_rate_at_k(retrieved_doc_ids: Sequence[str], relevant_doc_ids: Sequence[str], k: int = 4) -> float:
    """1.0 if at least one relevant document appears in top-k, else 0.0."""
    if not relevant_doc_ids:
        return 0.0
    rel_set = set(relevant_doc_ids)
    return 1.0 if any(doc_id in rel_set for doc_id in list(retrieved_doc_ids)[:k]) else 0.0


def reciprocal_rank(retrieved_doc_ids: Sequence[str], relevant_doc_ids: Sequence[str]) -> float:
    """1 / rank of the first relevant document (1-indexed), or 0.0 if none found."""
    rel_set = set(relevant_doc_ids)
    for idx, doc_id in enumerate(retrieved_doc_ids, start=1):
        if doc_id in rel_set:
            return 1.0 / idx
    return 0.0


def ndcg_at_k(
    retrieved_doc_ids: Sequence[str],
    relevance_grades_by_doc: Dict[str, int],
    k: int = 4,
) -> float:
    """Graded NDCG@k using first-occurrence document deduplication."""
    if not relevance_grades_by_doc:
        return 0.0
    ideal_grades = sorted((g for g in relevance_grades_by_doc.values() if g > 0), reverse=True)[:k]
    if not ideal_grades:
        return 0.0

    idcg = sum((2**g - 1) / math.log2(idx + 2) for idx, g in enumerate(ideal_grades))
    if idcg == 0.0:
        return 0.0

    deduped = _dedupe_preserve_order(retrieved_doc_ids)[:k]
    dcg = 0.0
    for idx, doc_id in enumerate(deduped):
        grade = relevance_grades_by_doc.get(doc_id, 0)
        if grade > 0:
            dcg += (2**grade - 1) / math.log2(idx + 2)
    return dcg / idcg


def latency_percentiles(latencies_ms: Sequence[float]) -> Dict[str, float]:
    """Compute average, P50, and P95 latency in milliseconds."""
    if not latencies_ms:
        return {"avg_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0}
    sorted_vals = sorted(float(v) for v in latencies_ms)
    n = len(sorted_vals)
    avg_ms = sum(sorted_vals) / n
    p50_idx = min(n - 1, int(round(0.50 * (n - 1))))
    p95_idx = min(n - 1, int(math.ceil(0.95 * n)) - 1)
    return {
        "avg_ms": round(avg_ms, 2),
        "p50_ms": round(sorted_vals[p50_idx], 2),
        "p95_ms": round(sorted_vals[max(0, p95_idx)], 2),
    }


def aggregate_retrieval_metrics(per_query_results: Sequence[Dict[str, object]], k: int = 4) -> Dict[str, object]:
    """Aggregate retrieval metrics across answerable queries."""
    answerable = [r for r in per_query_results if r.get("answerable", True)]
    n = len(answerable)
    if n == 0:
        return {
            "answerable_count": 0,
            f"recall_at_{k}": 0.0,
            f"precision_at_{k}": 0.0,
            "mrr": 0.0,
            f"hit_rate_at_{k}": 0.0,
            f"ndcg_at_{k}": 0.0,
            "latency": latency_percentiles([]),
        }

    all_latencies = [float(r["latency_ms"]) for r in per_query_results if "latency_ms" in r]
    return {
        "answerable_count": n,
        f"recall_at_{k}": round(sum(float(r[f"recall_at_{k}"]) for r in answerable) / n, 4),
        f"precision_at_{k}": round(sum(float(r[f"precision_at_{k}"]) for r in answerable) / n, 4),
        "mrr": round(sum(float(r["mrr"]) for r in answerable) / n, 4),
        f"hit_rate_at_{k}": round(sum(float(r[f"hit_rate_at_{k}"]) for r in answerable) / n, 4),
        f"ndcg_at_{k}": round(sum(float(r[f"ndcg_at_{k}"]) for r in answerable) / n, 4),
        "latency": latency_percentiles(all_latencies),
    }
