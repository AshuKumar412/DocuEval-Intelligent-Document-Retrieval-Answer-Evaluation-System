"""Storage integrity checks across SQLite, ChromaDB, and local disk (read-only diagnostics)."""

from pathlib import Path
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from app.models.db_models import Document, DocumentChunk
from app.vectorstore.chroma_client import COLLECTION_MAP, ChromaVectorStore

IN_PROGRESS_STATUSES = {
    "UPLOADED",
    "VALIDATING",
    "EXTRACTING",
    "CHUNKING",
    "EMBEDDING",
    "INDEXING",
}


def check_storage_integrity(db: Session, vector_store: ChromaVectorStore) -> Dict[str, Any]:
    """
    Detect inconsistencies across SQLite, ChromaDB, and filesystem without mutating data.
    """
    docs = db.query(Document).all()
    doc_map = {d.id: d for d in docs}

    missing_source_files: List[Dict[str, str]] = []
    incomplete_ingestions: List[Dict[str, str]] = []

    for d in docs:
        if not Path(d.file_path).exists():
            missing_source_files.append({"document_id": d.id, "filename": d.original_filename})
        if d.status in IN_PROGRESS_STATUSES:
            incomplete_ingestions.append(
                {"document_id": d.id, "filename": d.original_filename, "status": d.status}
            )

    chunks = db.query(DocumentChunk).all()
    orphaned_chunks: List[str] = []
    expected_ids_by_strategy: Dict[str, set[str]] = {"simple": set(), "semantic": set()}

    for c in chunks:
        parent = doc_map.get(c.document_id)
        if parent is None or parent.status != "COMPLETED":
            orphaned_chunks.append(c.id)
        elif c.chunking_strategy in expected_ids_by_strategy:
            expected_ids_by_strategy[c.chunking_strategy].add(c.id)

    missing_vectors: List[str] = []
    for strategy in COLLECTION_MAP:
        col = vector_store.get_or_create_collection(strategy)
        existing_ids = set((col.get(include=[]) or {}).get("ids", []))
        for cid in expected_ids_by_strategy.get(strategy, set()):
            if cid not in existing_ids:
                missing_vectors.append(cid)

    healthy = (
        not missing_source_files
        and not incomplete_ingestions
        and not orphaned_chunks
        and not missing_vectors
    )

    return {
        "healthy": healthy,
        "summary": {
            "missing_source_files": len(missing_source_files),
            "incomplete_ingestions": len(incomplete_ingestions),
            "orphaned_chunks": len(orphaned_chunks),
            "missing_vectors": len(missing_vectors),
        },
        "details": {
            "missing_source_files": missing_source_files[:20],
            "incomplete_ingestions": incomplete_ingestions[:20],
            "orphaned_chunk_ids": orphaned_chunks[:20],
            "missing_vector_ids": missing_vectors[:20],
        },
    }
