"""Four-strategy retrieval engine: simple, semantic, hybrid (RRF), and hybrid + rerank."""

import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.embeddings.embedder import EmbeddingEngine, get_embedding_engine
from app.reranking.reranker import RerankerEngine, get_reranker_engine
from app.retrieval.bm25_engine import search_bm25
from app.vectorstore.chroma_client import ChromaVectorStore, get_vector_store

VALID_STRATEGIES = ("simple", "semantic", "hybrid", "hybrid_rerank")


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_name: str
    page_number: Optional[int]
    page_range: Optional[str]
    chunk_index: int
    chunking_strategy: str
    text: str
    vector_score: Optional[float] = None
    vector_rank: Optional[int] = None
    bm25_score: Optional[float] = None
    bm25_rank: Optional[int] = None
    rrf_score: Optional[float] = None
    rrf_rank: Optional[int] = None
    rerank_score: Optional[float] = None
    rerank_rank: Optional[int] = None
    final_score: float = 0.0
    final_rank: int = 0


@dataclass
class RetrievalOutput:
    query: str
    strategy: str
    top_k: int
    results: List[RetrievedChunk]
    latency_ms: float
    embedding_latency_ms: float
    rerank_latency_ms: float


def _vector_search(
    vs: ChromaVectorStore,
    embedder: EmbeddingEngine,
    query: str,
    collection_strategy: str,
    top_k: int,
    document_ids: Optional[List[str]] = None,
) -> tuple[List[RetrievedChunk], float]:
    t0 = time.perf_counter()
    query_vec = embedder.embed_query(query)
    emb_ms = (time.perf_counter() - t0) * 1000.0

    where: Optional[Dict[str, Any]] = None
    if document_ids:
        if len(document_ids) == 1:
            where = {"document_id": document_ids[0]}
        else:
            where = {"document_id": {"$in": document_ids}}

    raw = vs.query(
        strategy=collection_strategy,
        query_embedding=query_vec,
        top_k=top_k,
        where=where,
    )

    ids = raw.get("ids", [[]])[0]
    docs = raw.get("documents", [[]])[0]
    metas = raw.get("metadatas", [[]])[0]
    dists = raw.get("distances", [[]])[0]

    hits: List[RetrievedChunk] = []
    for rank_idx, (cid, text, meta, dist) in enumerate(zip(ids, docs, metas, dists), start=1):
        # Chroma cosine distance in [0, 2]; similarity = 1 - dist
        sim_score = float(1.0 - dist)
        raw_page = meta.get("page_number", -1)
        page_num = int(raw_page) if isinstance(raw_page, (int, float)) and raw_page >= 0 else None
        hits.append(
            RetrievedChunk(
                chunk_id=cid,
                document_id=str(meta.get("document_id", "")),
                document_name=str(meta.get("document_name", "")),
                page_number=page_num,
                page_range=meta.get("page_range"),
                chunk_index=int(meta.get("chunk_index", 0)),
                chunking_strategy=str(meta.get("chunking_strategy", collection_strategy)),
                text=text,
                vector_score=sim_score,
                vector_rank=rank_idx,
                final_score=sim_score,
                final_rank=rank_idx,
            )
        )
    return hits, emb_ms


def _apply_rrf(
    vector_hits: List[RetrievedChunk],
    bm25_hits: List,
    rrf_k: int,
    vector_weight: float,
    bm25_weight: float,
) -> List[RetrievedChunk]:
    """Combine vector and BM25 rankings using Reciprocal Rank Fusion."""
    merged: Dict[str, RetrievedChunk] = {}

    for hit in vector_hits:
        merged[hit.chunk_id] = hit

    for b in bm25_hits:
        if b.chunk_id in merged:
            item = merged[b.chunk_id]
            item.bm25_score = b.score
            item.bm25_rank = b.rank
        else:
            merged[b.chunk_id] = RetrievedChunk(
                chunk_id=b.chunk_id,
                document_id=b.document_id,
                document_name=b.document_name,
                page_number=b.page_number,
                page_range=b.page_range,
                chunk_index=b.chunk_index,
                chunking_strategy=b.chunking_strategy,
                text=b.text,
                bm25_score=b.score,
                bm25_rank=b.rank,
            )

    for item in merged.values():
        score = 0.0
        if item.vector_rank is not None:
            score += vector_weight / (rrf_k + item.vector_rank)
        if item.bm25_rank is not None:
            score += bm25_weight / (rrf_k + item.bm25_rank)
        item.rrf_score = score
        item.final_score = score

    ranked = sorted(merged.values(), key=lambda x: x.rrf_score or 0.0, reverse=True)
    for idx, item in enumerate(ranked, start=1):
        item.rrf_rank = idx
        item.final_rank = idx
    return ranked


def retrieve(
    db: Session,
    query: str,
    strategy: str = "hybrid_rerank",
    top_k: int = 5,
    similarity_threshold: Optional[float] = None,
    document_ids: Optional[List[str]] = None,
    vector_store: Optional[ChromaVectorStore] = None,
    embedding_engine: Optional[EmbeddingEngine] = None,
    reranker_engine: Optional[RerankerEngine] = None,
) -> RetrievalOutput:
    """Execute one of the four retrieval strategies."""
    if strategy not in VALID_STRATEGIES:
        raise ValueError(f"Invalid retrieval strategy '{strategy}'. Must be one of {VALID_STRATEGIES}.")

    settings = get_settings()
    vs = vector_store or get_vector_store()
    embedder = embedding_engine or get_embedding_engine()
    reranker = reranker_engine or get_reranker_engine()

    t_start = time.perf_counter()
    emb_ms = 0.0
    rerank_ms = 0.0

    if strategy == "simple":
        hits, emb_ms = _vector_search(vs, embedder, query, "simple", top_k, document_ids)
        if similarity_threshold is not None:
            hits = [h for h in hits if (h.vector_score or 0.0) >= similarity_threshold]
        results = hits[:top_k]

    elif strategy == "semantic":
        hits, emb_ms = _vector_search(vs, embedder, query, "semantic", top_k, document_ids)
        if similarity_threshold is not None:
            hits = [h for h in hits if (h.vector_score or 0.0) >= similarity_threshold]
        results = hits[:top_k]

    elif strategy == "hybrid":
        candidate_k = max(top_k * 3, 15)
        vec_hits, emb_ms = _vector_search(vs, embedder, query, "simple", candidate_k, document_ids)
        bm25_hits = search_bm25(db, query, strategy="simple", top_k=candidate_k, document_ids=document_ids)
        fused = _apply_rrf(
            vec_hits,
            bm25_hits,
            rrf_k=settings.RRF_K,
            vector_weight=settings.VECTOR_WEIGHT,
            bm25_weight=settings.BM25_WEIGHT,
        )
        results = fused[:top_k]

    else:  # hybrid_rerank
        candidate_k = max(top_k * 4, 20)
        vec_hits, emb_ms = _vector_search(vs, embedder, query, "simple", candidate_k, document_ids)
        bm25_hits = search_bm25(db, query, strategy="simple", top_k=candidate_k, document_ids=document_ids)
        fused = _apply_rrf(
            vec_hits,
            bm25_hits,
            rrf_k=settings.RRF_K,
            vector_weight=settings.VECTOR_WEIGHT,
            bm25_weight=settings.BM25_WEIGHT,
        )
        candidates = fused[:candidate_k]

        if candidates:
            t_rr = time.perf_counter()
            scores = reranker.score_pairs(query, [c.text for c in candidates])
            rerank_ms = (time.perf_counter() - t_rr) * 1000.0
            for item, sc in zip(candidates, scores):
                item.rerank_score = sc
                item.final_score = sc
            candidates.sort(key=lambda x: x.rerank_score if x.rerank_score is not None else -1e9, reverse=True)
            for idx, item in enumerate(candidates, start=1):
                item.rerank_rank = idx
                item.final_rank = idx

        results = candidates[:top_k]

    total_ms = (time.perf_counter() - t_start) * 1000.0
    return RetrievalOutput(
        query=query,
        strategy=strategy,
        top_k=top_k,
        results=results,
        latency_ms=round(total_ms, 2),
        embedding_latency_ms=round(emb_ms, 2),
        rerank_latency_ms=round(rerank_ms, 2),
    )
