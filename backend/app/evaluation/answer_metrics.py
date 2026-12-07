"""Answer-level evaluation metrics for enterprise RAG evaluation."""

from __future__ import annotations

import re
import time
from typing import Dict, List, Sequence

_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "is", "are",
    "was", "were", "be", "been", "with", "by", "as", "at", "from", "that", "this",
    "it", "under", "current", "policy", "document",
}

_ABSTENTION_MARKERS = (
    "not specified",
    "not mentioned",
    "not provided",
    "not found",
    "no information",
    "insufficient evidence",
    "cannot determine",
    "cannot be determined",
    "does not contain",
    "do not contain",
    "not covered",
    "not available",
    "unable to answer",
)


def _tokenize(text: str) -> List[str]:
    return [t for t in re.findall(r"[a-z0-9.%$-]+", text.lower()) if t not in _STOPWORDS]


def token_f1(prediction: str, reference: str) -> float:
    """Compute token-level F1 between prediction and reference answer."""
    pred_tokens = _tokenize(prediction)
    ref_tokens = _tokenize(reference)
    if not pred_tokens or not ref_tokens:
        return 0.0
    pred_counts: Dict[str, int] = {}
    for tok in pred_tokens:
        pred_counts[tok] = pred_counts.get(tok, 0) + 1
    ref_counts: Dict[str, int] = {}
    for tok in ref_tokens:
        ref_counts[tok] = ref_counts.get(tok, 0) + 1
    overlap = sum(min(pred_counts[t], ref_counts.get(t, 0)) for t in pred_counts)
    if overlap == 0:
        return 0.0
    precision = overlap / len(pred_tokens)
    recall = overlap / len(ref_tokens)
    return round(2 * precision * recall / (precision + recall), 4)


def essential_fact_coverage(answer: str, essential_facts: Sequence[str]) -> float:
    """Fraction of gold essential facts appearing in the generated answer."""
    if not essential_facts:
        return 1.0
    lower_ans = answer.lower()
    hits = 0
    for fact in essential_facts:
        fact_lower = fact.lower().strip()
        if fact_lower in lower_ans:
            hits += 1
        else:
            fact_tokens = _tokenize(fact_lower)
            if fact_tokens and all(tok in lower_ans for tok in fact_tokens):
                hits += 1
    return round(hits / len(essential_facts), 4)


def context_faithfulness(answer: str, retrieved_contexts: Sequence[str]) -> float:
    """Fraction of non-stopword answer tokens grounded in retrieved contexts."""
    ans_tokens = set(_tokenize(answer))
    if not ans_tokens:
        return 0.0
    ctx_tokens = set(_tokenize(" ".join(retrieved_contexts)))
    if not ctx_tokens:
        return 0.0
    return round(len(ans_tokens & ctx_tokens) / len(ans_tokens), 4)


def is_abstention(answer: str) -> bool:
    """Return True if the answer explicitly abstains due to missing evidence."""
    lower = answer.lower()
    return any(marker in lower for marker in _ABSTENTION_MARKERS)


def evaluate_answer_against_gold(
    answer: str,
    expected_answer: str,
    essential_facts: Sequence[str],
    answerable: bool,
    retrieved_contexts: Sequence[str],
) -> Dict[str, object]:
    """Compute groundedness, fact coverage, token F1, and abstention metrics."""
    abstained = is_abstention(answer)
    if not answerable:
        return {
            "answerable": False,
            "abstained": abstained,
            "correct_abstention": abstained,
            "fact_coverage": None,
            "token_f1": None,
            "faithfulness": context_faithfulness(answer, retrieved_contexts),
        }

    return {
        "answerable": True,
        "abstained": abstained,
        "correct_abstention": None,
        "fact_coverage": essential_fact_coverage(answer, essential_facts),
        "token_f1": token_f1(answer, expected_answer),
        "faithfulness": context_faithfulness(answer, retrieved_contexts),
    }


def evaluate_ollama_answer(
    query: str,
    retrieved_chunks: Sequence[object],
    ollama_service: object,
    question_meta: Dict[str, object],
) -> Dict[str, object]:
    """Run live Ollama generation on retrieved chunks and evaluate against gold."""
    start = time.perf_counter()
    try:
        resp = ollama_service.generate_answer(query=query, chunks=list(retrieved_chunks))
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        answer_text = resp.get("answer", "") if isinstance(resp, dict) else getattr(resp, "answer", str(resp))
        contexts = [str(c["text"] if isinstance(c, dict) else getattr(c, "text", "")) for c in retrieved_chunks]
        metrics = evaluate_answer_against_gold(
            answer=answer_text,
            expected_answer=str(question_meta.get("expected_answer", "")),
            essential_facts=list(question_meta.get("essential_facts", [])),
            answerable=bool(question_meta.get("answerable", True)),
            retrieved_contexts=contexts,
        )
        return {
            "status": "OK",
            "answer": answer_text,
            "latency_ms": elapsed_ms,
            "metrics": metrics,
        }
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return {
            "status": "BLOCKED",
            "error": str(exc),
            "answer": "",
            "latency_ms": elapsed_ms,
            "metrics": None,
        }
