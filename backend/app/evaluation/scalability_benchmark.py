"""Scalability benchmark measuring real ingestion, indexing, and retrieval latency."""

from __future__ import annotations

import argparse
import csv
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from sqlalchemy.orm import sessionmaker

from app.chunking.chunker import simple_chunk_pages
from app.core.config import PROJECT_ROOT
from app.database.session import Base, get_engine
from app.embeddings.embedder import EmbeddingEngine
from app.evaluation.retrieval_metrics import latency_percentiles
from app.extraction.extractor import ExtractedPage
from app.models.db_models import Document, DocumentChunk
from app.reranking.reranker import RerankerEngine
from app.retrieval.retriever import retrieve
from app.vectorstore.chroma_client import ChromaVectorStore

DEFAULT_RESULTS_DIR = PROJECT_ROOT / "evaluation" / "results"

_TOPICS = [
    ("parental leave", "Primary caregivers receive 18 weeks paid leave and secondary caregivers receive 10 weeks."),
    ("remote work", "Eligible employees may work remotely up to 3 days per week with manager approval."),
    ("sla uptime", "Enterprise Gold SLA guarantees 99.95% monthly uptime with 15-minute P1 response."),
    ("data retention", "Audit logs are retained for 7 years and encrypted at rest using AES-256."),
    ("expense travel", "Domestic meal per diem is $75 per day and economy airfare is standard."),
]


def _dir_size_mb(path: Path) -> float:
    total = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    return round(total / (1024 * 1024), 3)


def run_scalability_for_count(
    doc_count: int,
    use_mock: bool = True,
    query_count: int = 20,
) -> Dict[str, object]:
    """Ingest `doc_count` synthetic documents and measure indexing & query latency."""
    embedder = EmbeddingEngine(use_mock=use_mock)
    reranker = RerankerEngine(use_mock=use_mock)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp = Path(tmpdir)
        engine = get_engine(f"sqlite:///{tmp / 'scale.db'}")
        Base.metadata.create_all(bind=engine)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()
        vs = ChromaVectorStore(persist_directory=str(tmp / "chroma"))

        try:
            t_ingest_start = time.perf_counter()
            total_chunks = 0
            batch_ids: List[str] = []
            batch_texts: List[str] = []
            batch_metas: List[Dict[str, object]] = []

            for i in range(doc_count):
                topic, body = _TOPICS[i % len(_TOPICS)]
                text = (
                    f"Synthetic Document {i + 1} - {topic.title()} Policy.\n"
                    f"Section 1: {body} Reference code DOC-SCALE-{i + 1:04d}.\n"
                    f"Section 2: Annual review applies to division {i % 12} with compliance tracking."
                )
                doc = Document(
                    filename=f"scale_doc_{i + 1:04d}.txt",
                    original_filename=f"scale_doc_{i + 1:04d}.txt",
                    file_path=str(tmp / f"scale_doc_{i + 1:04d}.txt"),
                    file_type="txt",
                    file_size=len(text.encode("utf-8")),
                    file_hash=f"scale-{doc_count}-{i}",
                    page_count=1,
                    status="PROCESSED",
                )
                db.add(doc)
                db.flush()

                chunks = simple_chunk_pages(
                    [ExtractedPage(page_number=1, text=text)],
                    document_id=doc.id,
                    document_name=doc.filename,
                    file_hash=doc.file_hash,
                    chunk_size=1000,
                    overlap=150,
                )
                for c in chunks:
                    cid = f"{doc.id}_simple_{c.chunk_index}"
                    batch_ids.append(cid)
                    batch_texts.append(c.text)
                    batch_metas.append(
                        {
                            "document_id": doc.id,
                            "document_name": doc.filename,
                            "chunk_index": c.chunk_index,
                            "page_number": c.page_number,
                            "strategy": "simple",
                        }
                    )
                    db.add(
                        DocumentChunk(
                            id=cid,
                            document_id=doc.id,
                            document_name=doc.filename,
                            file_hash=doc.file_hash,
                            chunking_strategy="simple",
                            chunk_index=c.chunk_index,
                            page_number=c.page_number,
                            text=c.text,
                            char_count=len(c.text),
                        )
                    )
                    total_chunks += 1

                if len(batch_texts) >= 100:
                    embs = embedder.embed_texts(batch_texts)
                    vs.add_chunks("simple", batch_ids, embs, batch_texts, batch_metas)
                    batch_ids, batch_texts, batch_metas = [], [], []

            if batch_texts:
                embs = embedder.embed_texts(batch_texts)
                vs.add_chunks("simple", batch_ids, embs, batch_texts, batch_metas)
            db.commit()
            ingest_seconds = round(time.perf_counter() - t_ingest_start, 3)

            latencies_ms: List[float] = []
            queries = [
                f"What is the policy for {t[0]}?" for t in _TOPICS
            ]
            for q_idx in range(query_count):
                q = queries[q_idx % len(queries)]
                t0 = time.perf_counter()
                retrieve(
                    db=db,
                    query=q,
                    strategy="hybrid_rerank",
                    top_k=4,
                    vector_store=vs,
                    embedding_engine=embedder,
                    reranker_engine=reranker,
                )
                latencies_ms.append(round((time.perf_counter() - t0) * 1000.0, 2))

            lat_stats = latency_percentiles(latencies_ms)
            return {
                "doc_count": doc_count,
                "chunk_count": total_chunks,
                "mode": "mock" if use_mock else "real_embeddings",
                "ingest_total_seconds": ingest_seconds,
                "docs_per_second": round(doc_count / ingest_seconds, 2) if ingest_seconds > 0 else 0.0,
                "storage_mb": _dir_size_mb(tmp),
                "query_count": query_count,
                "avg_query_ms": lat_stats["avg_ms"],
                "p50_query_ms": lat_stats["p50_ms"],
                "p95_query_ms": lat_stats["p95_ms"],
            }
        finally:
            db.close()


def run_scalability_suite(
    counts: Sequence[int] = (100, 1000),
    results_dir: Path = DEFAULT_RESULTS_DIR,
    use_mock: bool = True,
) -> Dict[str, object]:
    """Run scalability benchmarks for each configured document count."""
    rows = [run_scalability_for_count(c, use_mock=use_mock) for c in counts]
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "mock" if use_mock else "real_embeddings",
        "results": rows,
    }
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "scalability_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    with (results_dir / "scalability_results.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return payload


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run DocuEval scalability benchmark")
    parser.add_argument("--counts", nargs="+", type=int, default=[100, 1000])
    parser.add_argument("--real", action="store_true", help="Use real SentenceTransformer embeddings")
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    args = parser.parse_args(argv)

    use_mock = not args.real and os.getenv("USE_MOCK_EMBEDDINGS", "true").lower() == "true"
    payload = run_scalability_suite(counts=args.counts, results_dir=args.results_dir, use_mock=use_mock)
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
