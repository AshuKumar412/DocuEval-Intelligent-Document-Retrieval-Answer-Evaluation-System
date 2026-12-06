"""Measure real extraction, chunking, embedding, indexing, retrieval, and memory metrics."""

import json
import os
import platform
import tempfile
import time
from pathlib import Path

os.environ.setdefault("USE_MOCK_EMBEDDINGS", "true")

import pymupdf as fitz  # noqa: E402
from docx import Document as DocxDocument  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.chunking.chunker import semantic_chunk_pages, simple_chunk_pages  # noqa: E402
from app.database.session import Base, get_engine  # noqa: E402
from app.embeddings.embedder import EmbeddingEngine  # noqa: E402
from app.extraction.extractor import extract_docx, extract_pdf  # noqa: E402
from app.ingestion.pipeline import process_document, save_uploaded_document  # noqa: E402
from app.retrieval.retriever import VALID_STRATEGIES, retrieve  # noqa: E402
from app.vectorstore.chroma_client import ChromaVectorStore  # noqa: E402


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp = Path(tmpdir)
        pdf_path = tmp / "perf.pdf"
        doc = fitz.open()
        for i in range(5):
            p = doc.new_page()
            p.insert_text(
                (72, 72),
                f"Page {i+1}: Enterprise RAG systems measure Recall@5, Precision@5, MRR, and faithfulness. "
                "Cross-encoder reranking improves precision on complex technical queries.",
            )
        doc.save(str(pdf_path))
        doc.close()

        docx_path = tmp / "perf.docx"
        d = DocxDocument()
        for i in range(5):
            d.add_paragraph(f"Paragraph {i+1}: DocuEval supports local embeddings and ChromaDB storage.")
        d.save(str(docx_path))

        t0 = time.perf_counter()
        pdf_ext = extract_pdf(pdf_path)
        pdf_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        t0 = time.perf_counter()
        extract_docx(docx_path)
        docx_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        embedder = EmbeddingEngine()
        t0 = time.perf_counter()
        s_chunks = simple_chunk_pages(pdf_ext.pages, "d1", "perf.pdf", "h1")
        simple_chunk_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        t0 = time.perf_counter()
        m_chunks = semantic_chunk_pages(pdf_ext.pages, "d1", "perf.pdf", "h1", embedder.embed_texts)
        semantic_chunk_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        t0 = time.perf_counter()
        embedder.embed_texts([c.text for c in s_chunks])
        embed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        engine = get_engine(f"sqlite:///{tmp / 'perf.db'}")
        Base.metadata.create_all(bind=engine)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()
        vs = ChromaVectorStore(persist_directory=str(tmp / "chroma"))

        doc_rec = save_uploaded_document(
            db, "perf.pdf", "application/pdf", pdf_path.read_bytes(), upload_dir=tmp / "uploads"
        )
        t0 = time.perf_counter()
        process_document(doc_rec.id, db, vector_store=vs, embedding_engine=embedder)
        full_ingest_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        retrieval_latencies = {}
        for strat in VALID_STRATEGIES:
            out = retrieve(
                db, "How does cross-encoder reranking help?", strategy=strat, top_k=3,
                vector_store=vs, embedding_engine=embedder,
            )
            retrieval_latencies[strat] = {
                "total_ms": out.latency_ms,
                "embedding_ms": out.embedding_latency_ms,
                "rerank_ms": out.rerank_latency_ms,
            }

        db.close()
        engine.dispose()

        report = {
            "hardware": {
                "os": platform.platform(),
                "cpu_count": os.cpu_count(),
                "use_mock_embeddings": embedder.use_mock,
            },
            "timings_ms": {
                "pdf_5page_extraction": pdf_ms,
                "docx_extraction": docx_ms,
                "simple_chunking": simple_chunk_ms,
                "semantic_chunking": semantic_chunk_ms,
                "embedding_batch": embed_ms,
                "full_ingestion_pipeline": full_ingest_ms,
            },
            "retrieval_latencies": retrieval_latencies,
        }
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
