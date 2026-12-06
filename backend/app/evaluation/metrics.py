"""Retrieval, answer quality, and regression evaluation metrics."""

import re
from typing import Any, Dict, List, Optional, Set, Tuple

from app.embeddings.embedder import EmbeddingEngine
from app.retrieval.retriever import RetrievedChunk


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _extract_numbers(text: str) -> Set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?%?\b", text))


def is_chunk_relevant(
    chunk: RetrievedChunk,
    expected_sources: List[str],
    expected_pages: List[int],
    relevant_chunk_ids: List[str],
    reference_text: Optional[str] = None,
) -> bool:
    """Determine if a retrieved chunk matches ground truth relevance criteria."""
    if relevant_chunk_ids:
        return chunk.chunk_id in relevant_chunk_ids

    source_match = False
    if expected_sources:
        chunk_doc = chunk.document_name.lower()
        source_match = any(
            s.lower() == chunk_doc or s.lower() in chunk_doc
            for s in expected_sources
            if s
        )
    else:
        source_match = True

    if not source_match:
        return False

    if expected_pages and chunk.page_number is not None:
        if chunk.page_number not in expected_pages:
            return False

    if reference_text:
        ref_tokens = {t for t in _tokenize(reference_text) if len(t) > 3}
        chunk_tokens = set(_tokenize(chunk.text))
        if ref_tokens and (len(ref_tokens & chunk_tokens) / len(ref_tokens)) < 0.25:
            return False

    return True


def compute_retrieval_metrics(
    retrieved: List[RetrievedChunk],
    expected_sources: List[str],
    expected_pages: List[int],
    relevant_chunk_ids: List[str],
    reference_text: Optional[str] = None,
) -> Dict[str, float]:
    """Compute Recall@1,3,5, Precision@1,3,5, and Reciprocal Rank."""
    relevance_flags = [
        is_chunk_relevant(c, expected_sources, expected_pages, relevant_chunk_ids, reference_text)
        for c in retrieved
    ]

    if relevant_chunk_ids:
        total_relevant = len(set(relevant_chunk_ids))
    elif expected_pages and expected_sources:
        total_relevant = max(len(expected_pages), 1)
    elif expected_sources:
        total_relevant = len(expected_sources)
    else:
        total_relevant = 1

    metrics: Dict[str, float] = {}
    for k in (1, 3, 5):
        top_flags = relevance_flags[:k]
        rel_in_k = sum(1 for f in top_flags if f)
        metrics[f"recall_at_{k}"] = round(min(rel_in_k / total_relevant, 1.0), 4) if total_relevant > 0 else 0.0
        metrics[f"precision_at_{k}"] = round(rel_in_k / k, 4)

    rr = 0.0
    for idx, flag in enumerate(relevance_flags, start=1):
        if flag:
            rr = round(1.0 / idx, 4)
            break
    metrics["reciprocal_rank"] = rr
    return metrics


def _token_f1(pred: str, ref: str) -> float:
    pred_toks = _tokenize(pred)
    ref_toks = _tokenize(ref)
    if not pred_toks or not ref_toks:
        return 0.0
    pred_set = set(pred_toks)
    ref_set = set(ref_toks)
    common = len(pred_set & ref_set)
    if common == 0:
        return 0.0
    prec = common / len(pred_set)
    rec = common / len(ref_set)
    return (2 * prec * rec) / (prec + rec)


def evaluate_answer_correctness(
    generated_answer: str,
    expected_answer: str,
    embedder: EmbeddingEngine,
) -> float:
    """
    Automated multi-signal answer correctness combining:
    - Dense embedding cosine similarity (0.60)
    - Key-term F1 (0.25)
    - Numeric/figure consistency (0.15)
    """
    if not generated_answer or not expected_answer:
        return 0.0

    vecs = embedder.embed_texts([generated_answer, expected_answer])
    sem_sim = max(0.0, min(1.0, EmbeddingEngine.cosine_similarity(vecs[0], vecs[1])))
    f1 = _token_f1(generated_answer, expected_answer)

    exp_nums = _extract_numbers(expected_answer)
    gen_nums = _extract_numbers(generated_answer)
    if exp_nums:
        num_score = len(exp_nums & gen_nums) / len(exp_nums)
    else:
        num_score = 1.0

    score = 0.60 * sem_sim + 0.25 * f1 + 0.15 * num_score
    return round(max(0.0, min(1.0, score)), 4)


def evaluate_faithfulness(
    generated_answer: str,
    retrieved_texts: List[str],
    embedder: EmbeddingEngine,
) -> float:
    """
    Automated claim-level faithfulness check:
    Splits the generated answer into sentences and checks each claim against retrieved chunks
    using semantic similarity and lexical support.
    """
    if not generated_answer or not generated_answer.strip():
        return 0.0
    if not retrieved_texts:
        # Abstention when no context is available is faithful
        if "insufficient" in generated_answer.lower() or "cannot determine" in generated_answer.lower():
            return 1.0
        return 0.0

    sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+|\n+", generated_answer.strip())
        if len(s.strip()) > 10
    ]
    if not sentences:
        sentences = [generated_answer.strip()]

    chunk_vecs = embedder.embed_texts(retrieved_texts)
    sent_vecs = embedder.embed_texts(sentences)

    supported_scores: List[float] = []
    for sent, s_vec in zip(sentences, sent_vecs):
        best_sim = max(EmbeddingEngine.cosine_similarity(s_vec, c_vec) for c_vec in chunk_vecs)
        s_toks = {t for t in _tokenize(sent) if len(t) > 3}
        best_lex = 0.0
        if s_toks:
            for txt in retrieved_texts:
                c_toks = set(_tokenize(txt))
                best_lex = max(best_lex, len(s_toks & c_toks) / len(s_toks))
        else:
            best_lex = 1.0

        claim_support = 0.65 * max(0.0, best_sim) + 0.35 * best_lex
        supported_scores.append(min(1.0, claim_support))

    return round(sum(supported_scores) / len(supported_scores), 4)


def check_regression(
    recall_at_5: Optional[float],
    mrr: Optional[float],
    faithfulness: Optional[float],
    total_questions: int,
    min_recall_at_5: float,
    min_mrr: float,
    min_faithfulness: float,
    evaluate_answers: bool,
) -> Tuple[bool, Dict[str, Any]]:
    """Evaluate metrics against configured regression thresholds."""
    if total_questions == 0:
        return True, {"status": "skipped", "reason": "Empty dataset"}

    checks: Dict[str, Any] = {}
    passed = True

    if recall_at_5 is not None:
        ok = recall_at_5 >= min_recall_at_5
        checks["recall_at_5"] = {"actual": recall_at_5, "threshold": min_recall_at_5, "passed": ok}
        if not ok:
            passed = False

    if mrr is not None:
        ok = mrr >= min_mrr
        checks["mrr"] = {"actual": mrr, "threshold": min_mrr, "passed": ok}
        if not ok:
            passed = False

    if evaluate_answers and faithfulness is not None:
        ok = faithfulness >= min_faithfulness
        checks["faithfulness"] = {"actual": faithfulness, "threshold": min_faithfulness, "passed": ok}
        if not ok:
            passed = False

    return passed, checks
