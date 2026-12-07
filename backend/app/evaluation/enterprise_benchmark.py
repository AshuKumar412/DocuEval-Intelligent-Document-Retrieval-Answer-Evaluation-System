"""Enterprise 50-question, 4-strategy RAG benchmark runner."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import PROJECT_ROOT
from app.database.session import Base, get_engine
from app.embeddings.embedder import EmbeddingEngine
from app.evaluation.answer_metrics import evaluate_ollama_answer
from app.evaluation.benchmark_validator import validate_enterprise_dataset
from app.evaluation.citation_metrics import evaluate_citations_for_query
from app.evaluation.retrieval_metrics import aggregate_retrieval_metrics, hit_rate_at_k, ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank
from app.ingestion.pipeline import process_document, save_uploaded_document
from app.llm.ollama_client import OllamaService
from app.models.db_models import DocumentChunk
from app.reranking.reranker import RerankerEngine
from app.retrieval.retriever import VALID_STRATEGIES, retrieve
from app.vectorstore.chroma_client import ChromaVectorStore

DEFAULT_DATASET_DIR = PROJECT_ROOT / "backend" / "data" / "evaluation" / "enterprise_rag"
DEFAULT_RESULTS_DIR = PROJECT_ROOT / "evaluation" / "results"


def _index_enterprise_corpus(
    docs_dir: Path,
    manifest_rows: Sequence[Dict[str, str]],
    upload_dir: Path,
    db: Session,
    vector_store: ChromaVectorStore,
    embedding_engine: EmbeddingEngine,
) -> Dict[str, str]:
    """Ingest and process all 18 enterprise documents via production pipeline."""
    doc_id_to_code: Dict[str, str] = {}

    for row in manifest_rows:
        doc_code = row["Document ID"]
        filename = row["Filename"]
        file_path = docs_dir / filename
        doc = save_uploaded_document(
            db=db,
            filename=filename,
            content_type="text/plain",
            content=file_path.read_bytes(),
            upload_dir=upload_dir,
        )
        process_document(doc.id, db, vector_store=vector_store, embedding_engine=embedding_engine)
        doc_id_to_code[str(doc.id)] = doc_code

    return doc_id_to_code


def _load_manifest(dataset_dir: Path) -> List[Dict[str, str]]:
    with (dataset_dir / "document_manifest.csv").open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _load_relevance_map(dataset_dir: Path) -> Dict[str, Dict[str, int]]:
    raw = json.loads((dataset_dir / "relevance_labels.json").read_text(encoding="utf-8"))
    out: Dict[str, Dict[str, int]] = {}
    for entry in raw:
        grades: Dict[str, int] = {}
        for lbl in entry["labels"]:
            doc_code = lbl["document_id"]
            grade = int(lbl["relevance_grade"])
            if grade > grades.get(doc_code, 0):
                grades[doc_code] = grade
        out[entry["question_id"]] = grades
    return out


def run_enterprise_benchmark(
    dataset_dir: Path = DEFAULT_DATASET_DIR,
    results_dir: Path = DEFAULT_RESULTS_DIR,
    top_k: int = 4,
    use_mock: bool = False,
    with_ollama: bool = False,
    ollama_limit: int = 12,
) -> Dict[str, object]:
    """Execute the full 50-question, 4-strategy enterprise benchmark."""
    validation = validate_enterprise_dataset(dataset_dir)
    if not validation["valid"]:
        raise RuntimeError(f"Dataset validation failed: {validation}")

    questions = json.loads((dataset_dir / "questions.json").read_text(encoding="utf-8"))
    manifest_rows = _load_manifest(dataset_dir)
    relevance_map = _load_relevance_map(dataset_dir)
    docs_dir = dataset_dir / "documents"

    embedding_engine = EmbeddingEngine(use_mock=use_mock)
    reranker_engine = RerankerEngine(use_mock=use_mock)

    per_question_rows: List[Dict[str, object]] = []
    strategy_summaries: Dict[str, Dict[str, object]] = {}
    unanswerable_summary: Dict[str, object] = {}
    best_strategy_chunks: Dict[str, List[Dict[str, object]]] = {}

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp = Path(tmpdir)
        engine = get_engine(f"sqlite:///{tmp / 'bench.db'}")
        Base.metadata.create_all(bind=engine)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()
        vs = ChromaVectorStore(persist_directory=str(tmp / "chroma"))

        try:
            t_idx_start = time.perf_counter()
            doc_id_to_code = _index_enterprise_corpus(
                docs_dir=docs_dir,
                manifest_rows=manifest_rows,
                upload_dir=tmp / "uploads",
                db=db,
                vector_store=vs,
                embedding_engine=embedding_engine,
            )
            idx_time_ms = round((time.perf_counter() - t_idx_start) * 1000.0, 2)
            simple_chunks = db.query(DocumentChunk).filter(DocumentChunk.chunking_strategy == "simple").count()
            semantic_chunks = db.query(DocumentChunk).filter(DocumentChunk.chunking_strategy == "semantic").count()

            for strategy in VALID_STRATEGIES:
                mode = "simple" if strategy == "simple" else "semantic"
                chunk_count = simple_chunks if mode == "simple" else semantic_chunks

                strategy_rows: List[Dict[str, object]] = []
                unans_rows: List[Dict[str, object]] = []

                for q in questions:
                    qid = q["question_id"]
                    answerable = bool(q["answerable"])
                    rel_docs = list(q["relevant_doc_ids"])
                    rel_pages = list(q["relevant_pages"])
                    grades = relevance_map.get(qid, {})

                    t0 = time.perf_counter()
                    output = retrieve(
                        db=db,
                        query=q["question"],
                        strategy=strategy,
                        top_k=top_k,
                        vector_store=vs,
                        embedding_engine=embedding_engine,
                        reranker_engine=reranker_engine,
                    )
                    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

                    retrieved_codes = [
                        doc_id_to_code.get(str(c.document_id), "")
                        for c in output.results
                    ]
                    cit = evaluate_citations_for_query(
                        db=db,
                        query=q["question"],
                        retrieved_chunks=output.results,
                        doc_id_to_code=doc_id_to_code,
                        relevant_doc_ids=rel_docs,
                        relevant_pages=rel_pages,
                        answerable=answerable,
                    )

                    if strategy == "hybrid_rerank":
                        best_strategy_chunks[qid] = output.results

                    row = {
                        "strategy": strategy,
                        "chunking_mode": mode,
                        "question_id": qid,
                        "category": q["category"],
                        "answerable": answerable,
                        "relevant_doc_ids": "|".join(rel_docs),
                        "retrieved_doc_ids": "|".join(retrieved_codes),
                        f"recall_at_{top_k}": round(recall_at_k(retrieved_codes, rel_docs, top_k), 4) if answerable else None,
                        f"precision_at_{top_k}": round(precision_at_k(retrieved_codes, rel_docs, top_k), 4) if answerable else None,
                        "mrr": round(reciprocal_rank(retrieved_codes, rel_docs), 4) if answerable else None,
                        f"hit_rate_at_{top_k}": round(hit_rate_at_k(retrieved_codes, rel_docs, top_k), 4) if answerable else None,
                        f"ndcg_at_{top_k}": round(ndcg_at_k(retrieved_codes, grades, top_k), 4) if answerable else None,
                        "citation_verification_rate": cit["citation_verification_rate"],
                        "cited_doc_hit": cit["cited_doc_hit"],
                        "cited_page_hit": cit["cited_page_hit"],
                        "evidence_sufficient": cit["evidence_sufficient"],
                        "sufficiency_confidence": cit["sufficiency_confidence"],
                        "correct_unanswerable_gate": cit["correct_unanswerable_gate"],
                        "latency_ms": latency_ms,
                    }
                    per_question_rows.append(row)
                    strategy_rows.append(row)
                    if not answerable:
                        unans_rows.append(row)

                agg = aggregate_retrieval_metrics(strategy_rows, k=top_k)
                answerable_rows = [r for r in strategy_rows if r["answerable"]]
                cit_verif_avg = round(
                    sum(float(r["citation_verification_rate"]) for r in answerable_rows) / len(answerable_rows), 4
                )
                doc_hit_rate = round(
                    sum(1.0 for r in answerable_rows if r["cited_doc_hit"]) / len(answerable_rows), 4
                )
                page_hit_rate = round(
                    sum(1.0 for r in answerable_rows if r["cited_page_hit"]) / len(answerable_rows), 4
                )
                unans_gate_rate = round(
                    sum(1.0 for r in unans_rows if r["correct_unanswerable_gate"]) / len(unans_rows), 4
                ) if unans_rows else 0.0

                strategy_summaries[strategy] = {
                    "strategy": strategy,
                    "chunking_mode": mode,
                    "chunk_count": chunk_count,
                    "index_time_ms": idx_time_ms,
                    **agg,
                    "citation_verification_rate": cit_verif_avg,
                    "cited_doc_hit_rate": doc_hit_rate,
                    "cited_page_hit_rate": page_hit_rate,
                    "unanswerable_gate_rate": unans_gate_rate,
                }
                unanswerable_summary[strategy] = {
                    "total_unanswerable": len(unans_rows),
                    "gated_insufficient_count": sum(1 for r in unans_rows if r["correct_unanswerable_gate"]),
                    "unanswerable_gate_rate": unans_gate_rate,
                    "avg_confidence": round(
                        sum(float(r["sufficiency_confidence"]) for r in unans_rows) / len(unans_rows), 4
                    ) if unans_rows else 0.0,
                }

            ollama_eval: Dict[str, object] = {
                "status": "NOT_VERIFIED",
                "reason": "Skipped (--with-ollama not requested)",
                "model": "llama3.2:3b",
                "evaluated_count": 0,
                "results": [],
            }
            if with_ollama:
                ollama = OllamaService()
                avail = ollama.check_availability()
                if not avail.get("reachable") or not avail.get("model_installed"):
                    ollama_eval = {
                        "status": "BLOCKED",
                        "reason": f"Ollama unavailable or model missing: {avail}",
                        "model": ollama.model,
                        "evaluated_count": 0,
                        "results": [],
                    }
                else:
                    # Sample across all categories including unanswerable
                    selected_qs = []
                    seen_cats = {}
                    for q in questions:
                        cat = q["category"]
                        if seen_cats.get(cat, 0) < 2 and len(selected_qs) < ollama_limit:
                            selected_qs.append(q)
                            seen_cats[cat] = seen_cats.get(cat, 0) + 1
                    eval_items = []
                    for q in selected_qs:
                        qid = q["question_id"]
                        res = evaluate_ollama_answer(
                            query=q["question"],
                            retrieved_chunks=best_strategy_chunks.get(qid, []),
                            ollama_service=ollama,
                            question_meta=q,
                        )
                        eval_items.append({"question_id": qid, "category": q["category"], **res})

                    ok_items = [x for x in eval_items if x["status"] == "OK" and x["metrics"]]
                    ans_ok = [x for x in ok_items if x["metrics"]["answerable"]]
                    unans_ok = [x for x in ok_items if not x["metrics"]["answerable"]]
                    ollama_eval = {
                        "status": "PASS" if len(ok_items) == len(eval_items) else "PARTIAL",
                        "model": ollama.model,
                        "evaluated_count": len(eval_items),
                        "succeeded_count": len(ok_items),
                        "avg_fact_coverage": round(
                            sum(x["metrics"]["fact_coverage"] for x in ans_ok) / len(ans_ok), 4
                        ) if ans_ok else None,
                        "avg_token_f1": round(
                            sum(x["metrics"]["token_f1"] for x in ans_ok) / len(ans_ok), 4
                        ) if ans_ok else None,
                        "avg_faithfulness": round(
                            sum(x["metrics"]["faithfulness"] for x in ans_ok) / len(ans_ok), 4
                        ) if ans_ok else None,
                        "unanswerable_abstention_rate": round(
                            sum(1.0 for x in unans_ok if x["metrics"]["correct_abstention"]) / len(unans_ok), 4
                        ) if unans_ok else None,
                        "avg_latency_ms": round(
                            sum(x["latency_ms"] for x in ok_items) / len(ok_items), 2
                        ) if ok_items else None,
                        "results": eval_items,
                    }
        finally:
            db.close()

    # Category breakdown for hybrid_rerank + all strategies
    category_rows: List[Dict[str, object]] = []
    categories = sorted({q["category"] for q in questions})
    for strategy in VALID_STRATEGIES:
        for cat in categories:
            cat_rows = [
                r for r in per_question_rows
                if r["strategy"] == strategy and r["category"] == cat and r["answerable"]
            ]
            if not cat_rows:
                continue
            n = len(cat_rows)
            category_rows.append(
                {
                    "strategy": strategy,
                    "category": cat,
                    "count": n,
                    f"recall_at_{top_k}": round(sum(float(r[f"recall_at_{top_k}"]) for r in cat_rows) / n, 4),
                    f"precision_at_{top_k}": round(sum(float(r[f"precision_at_{top_k}"]) for r in cat_rows) / n, 4),
                    "mrr": round(sum(float(r["mrr"]) for r in cat_rows) / n, 4),
                    f"ndcg_at_{top_k}": round(sum(float(r[f"ndcg_at_{top_k}"]) for r in cat_rows) / n, 4),
                    "avg_latency_ms": round(sum(float(r["latency_ms"]) for r in cat_rows) / n, 2),
                }
            )

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "mock" if use_mock else "real_embeddings_and_crossencoder",
        "embedding_model": "mock-deterministic" if use_mock else embedding_engine.model_name,
        "reranker_model": "mock-deterministic" if use_mock else reranker_engine.model_name,
        "top_k": top_k,
        "dataset": validation,
        "strategies": strategy_summaries,
        "unanswerable_evaluation": unanswerable_summary,
        "ollama_evaluation": {k: v for k, v in ollama_eval.items() if k != "results"},
    }

    results_dir.mkdir(parents=True, exist_ok=True)
    _write_outputs(
        results_dir=results_dir,
        payload=payload,
        strategy_summaries=strategy_summaries,
        per_question_rows=per_question_rows,
        unanswerable_summary=unanswerable_summary,
        category_rows=category_rows,
        ollama_eval=ollama_eval,
        top_k=top_k,
    )
    return payload


def _write_outputs(
    results_dir: Path,
    payload: Dict[str, object],
    strategy_summaries: Dict[str, Dict[str, object]],
    per_question_rows: List[Dict[str, object]],
    unanswerable_summary: Dict[str, object],
    category_rows: List[Dict[str, object]],
    ollama_eval: Dict[str, object],
    top_k: int,
) -> None:
    (results_dir / "strategy_comparison.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (results_dir / "per_question_results.json").write_text(json.dumps(per_question_rows, indent=2), encoding="utf-8")
    (results_dir / "unanswerable_results.json").write_text(json.dumps(unanswerable_summary, indent=2), encoding="utf-8")
    (results_dir / "ollama_answer_evaluation.json").write_text(json.dumps(ollama_eval, indent=2), encoding="utf-8")

    # strategy_comparison.csv
    strat_fields = [
        "strategy", "chunking_mode", "chunk_count", "answerable_count",
        f"recall_at_{top_k}", f"precision_at_{top_k}", "mrr", f"hit_rate_at_{top_k}", f"ndcg_at_{top_k}",
        "citation_verification_rate", "cited_doc_hit_rate", "cited_page_hit_rate",
        "unanswerable_gate_rate", "avg_latency_ms", "p50_latency_ms", "p95_latency_ms",
    ]
    with (results_dir / "strategy_comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=strat_fields)
        writer.writeheader()
        for s in VALID_STRATEGIES:
            item = strategy_summaries[s]
            writer.writerow(
                {
                    "strategy": item["strategy"],
                    "chunking_mode": item["chunking_mode"],
                    "chunk_count": item["chunk_count"],
                    "answerable_count": item["answerable_count"],
                    f"recall_at_{top_k}": item[f"recall_at_{top_k}"],
                    f"precision_at_{top_k}": item[f"precision_at_{top_k}"],
                    "mrr": item["mrr"],
                    f"hit_rate_at_{top_k}": item[f"hit_rate_at_{top_k}"],
                    f"ndcg_at_{top_k}": item[f"ndcg_at_{top_k}"],
                    "citation_verification_rate": item["citation_verification_rate"],
                    "cited_doc_hit_rate": item["cited_doc_hit_rate"],
                    "cited_page_hit_rate": item["cited_page_hit_rate"],
                    "unanswerable_gate_rate": item["unanswerable_gate_rate"],
                    "avg_latency_ms": item["latency"]["avg_ms"],
                    "p50_latency_ms": item["latency"]["p50_ms"],
                    "p95_latency_ms": item["latency"]["p95_ms"],
                }
            )

    # per_question_results.csv
    if per_question_rows:
        with (results_dir / "per_question_results.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(per_question_rows[0].keys()))
            writer.writeheader()
            writer.writerows(per_question_rows)

    # category_breakdown.csv
    if category_rows:
        with (results_dir / "category_breakdown.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(category_rows[0].keys()))
            writer.writeheader()
            writer.writerows(category_rows)

    # strategy_comparison.md
    lines = [
        "# Enterprise RAG Strategy Comparison (50 Questions, Top-K=4)",
        "",
        f"- **Generated At**: {payload['generated_at']}",
        f"- **Evaluation Mode**: `{payload['mode']}`",
        f"- **Embedding Model**: `{payload['embedding_model']}`",
        f"- **Reranker Model**: `{payload['reranker_model']}`",
        "",
        "| Strategy | Chunking | Recall@4 | Precision@4 | MRR | Hit Rate@4 | NDCG@4 | Citation Verif | Unans. Gate | Avg (ms) | P95 (ms) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in VALID_STRATEGIES:
        it = strategy_summaries[s]
        lines.append(
            f"| `{s}` | {it['chunking_mode']} | {it[f'recall_at_{top_k}']:.4f} | {it[f'precision_at_{top_k}']:.4f} | "
            f"{it['mrr']:.4f} | {it[f'hit_rate_at_{top_k}']:.4f} | {it[f'ndcg_at_{top_k}']:.4f} | "
            f"{it['citation_verification_rate']:.4f} | {it['unanswerable_gate_rate']:.4f} | "
            f"{it['latency']['avg_ms']:.2f} | {it['latency']['p95_ms']:.2f} |"
        )
    (results_dir / "strategy_comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def check_enterprise_thresholds(
    payload: Dict[str, object],
    min_recall_at_4: float = 0.80,
    min_mrr: float = 0.80,
    min_ndcg_at_4: float = 0.75,
) -> List[str]:
    """Validate hybrid_rerank metrics against minimum enterprise thresholds."""
    failures: List[str] = []
    best = payload["strategies"]["hybrid_rerank"]
    if best["recall_at_4"] < min_recall_at_4:
        failures.append(f"hybrid_rerank Recall@4 {best['recall_at_4']} < {min_recall_at_4}")
    if best["mrr"] < min_mrr:
        failures.append(f"hybrid_rerank MRR {best['mrr']} < {min_mrr}")
    if best["ndcg_at_4"] < min_ndcg_at_4:
        failures.append(f"hybrid_rerank NDCG@4 {best['ndcg_at_4']} < {min_ndcg_at_4}")
    return failures


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run DocuEval 50-question enterprise benchmark")
    parser.add_argument("--mock", action="store_true", help="Use deterministic mock embeddings/reranker (CI mode)")
    parser.add_argument("--with-ollama", action="store_true", help="Run live Ollama answer evaluation")
    parser.add_argument("--ollama-limit", type=int, default=12, help="Max questions for Ollama evaluation")
    parser.add_argument("--enforce-thresholds", action="store_true", help="Exit non-zero if thresholds fail")
    parser.add_argument("--min-recall", type=float, default=0.80)
    parser.add_argument("--min-mrr", type=float, default=0.80)
    parser.add_argument("--min-ndcg", type=float, default=0.75)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    args = parser.parse_args(argv)

    use_mock = args.mock or os.getenv("USE_MOCK_EMBEDDINGS", "false").lower() == "true"
    payload = run_enterprise_benchmark(
        dataset_dir=DEFAULT_DATASET_DIR,
        results_dir=args.results_dir,
        top_k=4,
        use_mock=use_mock,
        with_ollama=args.with_ollama,
        ollama_limit=args.ollama_limit,
    )
    print((args.results_dir / "strategy_comparison.md").read_text(encoding="utf-8"))
    summary_path = os.getenv("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as sf:
            sf.write("\n" + (args.results_dir / "strategy_comparison.md").read_text(encoding="utf-8"))
    if args.enforce_thresholds:
        failures = check_enterprise_thresholds(
            payload,
            min_recall_at_4=args.min_recall,
            min_mrr=args.min_mrr,
            min_ndcg_at_4=args.min_ndcg,
        )
        if failures:
            print("THRESHOLD FAILURES:", "; ".join(failures), file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
