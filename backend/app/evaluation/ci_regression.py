"""Deterministic CI regression evaluation script (runs without Ollama or GPU)."""

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ["USE_MOCK_EMBEDDINGS"] = "true"

from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.core.config import PROJECT_ROOT  # noqa: E402
from app.database.session import Base, get_engine  # noqa: E402
from app.embeddings.embedder import EmbeddingEngine  # noqa: E402
from app.evaluation.metrics import check_regression  # noqa: E402
from app.evaluation.runner import run_evaluation  # noqa: E402
from app.ingestion.pipeline import process_document, save_uploaded_document  # noqa: E402
from app.models.db_models import EvaluationDataset, EvaluationQuestion  # noqa: E402
from app.vectorstore.chroma_client import ChromaVectorStore  # noqa: E402


def main() -> int:
    thresholds_path = PROJECT_ROOT / "baseline_thresholds.json"
    fixture_path = PROJECT_ROOT / "backend" / "tests" / "fixtures" / "ci_eval_fixture.json"

    thresholds = json.loads(thresholds_path.read_text(encoding="utf-8"))
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp = Path(tmpdir)
        engine = get_engine(f"sqlite:///{tmp / 'ci.db'}")
        Base.metadata.create_all(bind=engine)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()
        vs = ChromaVectorStore(persist_directory=str(tmp / "chroma"))
        embedder = EmbeddingEngine(use_mock=True)

        try:
            for doc_item in fixture["documents"]:
                doc = save_uploaded_document(
                    db=db,
                    filename=doc_item["filename"],
                    content_type="text/plain",
                    content=doc_item["content"].encode("utf-8"),
                    upload_dir=tmp / "uploads",
                )
                process_document(doc.id, db, vector_store=vs, embedding_engine=embedder)

            ds = EvaluationDataset(
                name="CI Regression Fixture",
                description="Deterministic CI evaluation dataset",
                question_count=len(fixture["questions"]),
            )
            db.add(ds)
            db.flush()
            for q in fixture["questions"]:
                db.add(
                    EvaluationQuestion(
                        dataset_id=ds.id,
                        question=q["question"],
                        expected_answer=q["expected_answer"],
                        expected_source=q["expected_source"],
                        expected_sources=[q["expected_source"]],
                    )
                )
            db.commit()

            run = run_evaluation(
                db=db,
                dataset_id=ds.id,
                strategy=thresholds.get("strategy", "hybrid_rerank"),
                top_k=thresholds.get("top_k", 5),
                evaluate_answers=False,
                vector_store=vs,
                embedding_engine=embedder,
            )

            passed, details = check_regression(
                recall_at_5=run.recall_at_5,
                mrr=run.mrr,
                faithfulness=None,
                total_questions=run.total_questions,
                min_recall_at_5=thresholds["min_recall_at_5"],
                min_mrr=thresholds["min_mrr"],
                min_faithfulness=thresholds["min_faithfulness"],
                evaluate_answers=False,
            )

            print("=== DocuEval CI Regression Report ===")
            print(f"Strategy      : {run.retrieval_strategy}")
            print(f"Questions     : {run.total_questions}")
            print(f"Recall@5      : {run.recall_at_5} (min: {thresholds['min_recall_at_5']})")
            print(f"Precision@5   : {run.precision_at_5}")
            print(f"MRR           : {run.mrr} (min: {thresholds['min_mrr']})")
            print(f"Avg Latency   : {run.avg_retrieval_latency_ms} ms")
            print(f"Result        : {'PASSED' if passed else 'FAILED'}")
            print(f"Details       : {json.dumps(details)}")
            return 0 if passed else 1
        finally:
            db.close()
            engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
