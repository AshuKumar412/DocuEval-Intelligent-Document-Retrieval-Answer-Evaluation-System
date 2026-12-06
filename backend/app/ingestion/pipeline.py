"""Document ingestion pipeline: validation, extraction, chunking, embedding, indexing."""

import hashlib
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.chunking.chunker import semantic_chunk_pages, simple_chunk_pages
from app.core.config import get_settings
from app.core.logging import logger
from app.database.session import get_session_factory
from app.embeddings.embedder import EmbeddingEngine, get_embedding_engine
from app.extraction.extractor import extract_document
from app.models.db_models import Document, DocumentChunk
from app.monitoring.events import record_event
from app.vectorstore.chroma_client import ChromaVectorStore, get_vector_store


ALLOWED_MIME_PREFIXES = {
    "pdf": {"application/pdf"},
    "docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
    },
    "txt": {"text/plain", "application/octet-stream"},
}


def sanitize_filename(filename: str) -> str:
    """Prevent path traversal across POSIX/Windows paths and strip unsafe characters."""
    normalized = filename.replace("\\", "/")
    base = normalized.rsplit("/", 1)[-1].lstrip(".")
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned or "document"


def compute_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def validate_upload_file(
    filename: str,
    content_type: Optional[str],
    content: bytes,
) -> Tuple[str, str, str]:
    """Validate extension, size, and MIME type. Returns (safe_name, ext, sha256)."""
    settings = get_settings()
    if not filename:
        raise ValueError("Filename is required.")

    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower().lstrip(".")
    if ext not in settings.allowed_extensions_list:
        raise ValueError(
            f"Unsupported file extension '.{ext}'. Allowed: {', '.join(settings.allowed_extensions_list)}"
        )

    if len(content) == 0:
        raise ValueError("Uploaded file is empty (0 bytes).")

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise ValueError(
            f"File size ({len(content) / (1024 * 1024):.2f} MB) exceeds limit of {settings.MAX_UPLOAD_SIZE_MB} MB."
        )

    if content_type:
        ct = content_type.split(";")[0].strip().lower()
        allowed_mimes = ALLOWED_MIME_PREFIXES.get(ext, set())
        if ct and allowed_mimes and ct not in allowed_mimes:
            # Some browsers send generic octet-stream or empty; only reject clearly mismatched types
            if not (ct == "application/octet-stream" or (ext == "txt" and ct.startswith("text/"))):
                raise ValueError(f"Invalid MIME type '{ct}' for .{ext} file.")

    # Magic-byte / binary signature validation
    if ext == "pdf" and not content.lstrip().startswith(b"%PDF-"):
        raise ValueError("Invalid PDF signature: file header does not start with %PDF-.")
    if ext == "docx" and not content.startswith(b"PK"):
        raise ValueError("Invalid DOCX signature: file is not a valid OOXML archive.")
    if ext == "txt" and b"\x00" in content[:4096]:
        raise ValueError("Invalid TXT file: binary null bytes detected.")

    file_hash = compute_sha256(content)
    return safe_name, ext, file_hash


def save_uploaded_document(
    db: Session,
    filename: str,
    content_type: Optional[str],
    content: bytes,
    upload_dir: Optional[Path] = None,
    user_id: Optional[str] = None,
) -> Document:
    """Validate, check duplicate hash, save file to disk, and create Document record."""
    settings = get_settings()
    safe_name, ext, file_hash = validate_upload_file(filename, content_type, content)

    dup_q = db.query(Document).filter(Document.file_hash == file_hash)
    if user_id is not None:
        dup_q = dup_q.filter(Document.user_id == user_id)
    existing = dup_q.first()
    if existing:
        raise FileExistsError(
            f"Duplicate document detected: '{safe_name}' matches existing document '{existing.original_filename}'."
        )

    doc_id = str(uuid.uuid4())
    target_dir = upload_dir or settings.upload_path
    target_dir.mkdir(parents=True, exist_ok=True)
    disk_name = f"{doc_id}_{safe_name}"
    file_path = target_dir / disk_name
    file_path.write_bytes(content)

    doc = Document(
        id=doc_id,
        user_id=user_id,
        filename=disk_name,
        original_filename=safe_name,
        file_path=str(file_path),
        file_type=ext,
        mime_type=content_type,
        file_size=len(content),
        file_hash=file_hash,
        status="UPLOADED",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    record_event(db, "INFO", "ingestion", f"Uploaded document '{safe_name}'", {"document_id": doc_id})
    return doc


def process_document(
    document_id: str,
    db: Session,
    vector_store: Optional[ChromaVectorStore] = None,
    embedding_engine: Optional[EmbeddingEngine] = None,
) -> Document:
    """Execute extraction, simple & semantic chunking, embedding, and ChromaDB indexing."""
    settings = get_settings()
    vs = vector_store or get_vector_store()
    embedder = embedding_engine or get_embedding_engine()

    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise ValueError(f"Document {document_id} not found.")

    try:
        # 1. VALIDATING
        doc.status = "VALIDATING"
        doc.error_message = None
        db.commit()

        file_path = Path(doc.file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Stored file not found on disk: {doc.original_filename}")

        # 2. EXTRACTING
        doc.status = "EXTRACTING"
        db.commit()
        extraction = extract_document(file_path, doc.file_type)
        doc.page_count = extraction.page_count
        doc.doc_metadata = {
            **extraction.metadata,
            "warnings": extraction.warnings,
            "is_scanned_pdf": extraction.is_scanned_pdf,
        }
        db.commit()

        # 3. CHUNKING (Simple + Semantic)
        doc.status = "CHUNKING"
        db.commit()

        simple_chunks = simple_chunk_pages(
            pages=extraction.pages,
            document_id=doc.id,
            document_name=doc.original_filename,
            file_hash=doc.file_hash,
            chunk_size=settings.DEFAULT_CHUNK_SIZE,
            overlap=settings.DEFAULT_CHUNK_OVERLAP,
        )
        semantic_chunks = semantic_chunk_pages(
            pages=extraction.pages,
            document_id=doc.id,
            document_name=doc.original_filename,
            file_hash=doc.file_hash,
            embed_fn=embedder.embed_texts,
            similarity_threshold=settings.SEMANTIC_SIMILARITY_THRESHOLD,
            max_chunk_size=settings.SEMANTIC_MAX_CHUNK_SIZE,
        )

        if not simple_chunks and not semantic_chunks:
            raise ValueError("Document produced 0 chunks after extraction.")

        # 4. EMBEDDING
        doc.status = "EMBEDDING"
        db.commit()

        simple_texts = [c.text for c in simple_chunks]
        semantic_texts = [c.text for c in semantic_chunks]
        simple_embeddings = embedder.embed_texts(simple_texts) if simple_texts else []
        semantic_embeddings = embedder.embed_texts(semantic_texts) if semantic_texts else []

        # 5. INDEXING (Clean any prior chunks for safety, then store in SQLite + ChromaDB)
        doc.status = "INDEXING"
        db.commit()

        db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
        vs.delete_document_vectors(doc.id)

        all_chunks = simple_chunks + semantic_chunks
        for c in all_chunks:
            db.add(
                DocumentChunk(
                    id=c.chunk_id,
                    document_id=c.document_id,
                    document_name=c.document_name,
                    file_hash=c.file_hash,
                    chunking_strategy=c.chunking_strategy,
                    chunk_index=c.chunk_index,
                    page_number=c.page_number,
                    page_range=c.page_range,
                    text=c.text,
                    char_count=c.char_count,
                    chunk_metadata=c.metadata,
                )
            )

        if simple_chunks:
            vs.add_chunks(
                strategy="simple",
                ids=[c.chunk_id for c in simple_chunks],
                embeddings=simple_embeddings,
                documents=simple_texts,
                metadatas=[c.metadata for c in simple_chunks],
            )
        if semantic_chunks:
            vs.add_chunks(
                strategy="semantic",
                ids=[c.chunk_id for c in semantic_chunks],
                embeddings=semantic_embeddings,
                documents=semantic_texts,
                metadatas=[c.metadata for c in semantic_chunks],
            )

        # 6. COMPLETED
        doc.simple_chunk_count = len(simple_chunks)
        doc.semantic_chunk_count = len(semantic_chunks)
        doc.chunk_count = len(all_chunks)
        doc.status = "COMPLETED"
        doc.processed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(doc)

        record_event(
            db,
            "INFO",
            "ingestion",
            f"Processed '{doc.original_filename}' ({doc.simple_chunk_count} simple, {doc.semantic_chunk_count} semantic chunks)",
            {"document_id": doc.id},
        )
        return doc

    except Exception as exc:
        logger.error("Document processing failed for %s: %s", document_id, exc)
        db.rollback()
        # Clean up any partial chunks/vectors
        try:
            db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()
            vs.delete_document_vectors(document_id)
        except Exception:
            pass

        doc = db.query(Document).filter(Document.id == document_id).first()
        if doc:
            doc.status = "FAILED"
            doc.error_message = str(exc)
            db.commit()
            db.refresh(doc)
            record_event(
                db,
                "ERROR",
                "ingestion",
                f"Processing failed for '{doc.original_filename}': {exc}",
                {"document_id": document_id},
            )
        return doc


def process_document_background(document_id: str) -> None:
    """Background task wrapper creating its own SQLAlchemy session."""
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        process_document(document_id, db)
    finally:
        db.close()


def delete_document_and_data(
    document_id: str,
    db: Session,
    vector_store: Optional[ChromaVectorStore] = None,
) -> bool:
    """Delete document vectors from ChromaDB, file from disk, and metadata from SQLite."""
    vs = vector_store or get_vector_store()
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        return False

    name = doc.original_filename
    vs.delete_document_vectors(document_id)

    file_path = Path(doc.file_path)
    if file_path.exists():
        try:
            file_path.unlink()
        except OSError as exc:
            logger.warning("Could not delete file %s: %s", file_path, exc)

    db.delete(doc)
    db.commit()
    record_event(db, "INFO", "ingestion", f"Deleted document '{name}'", {"document_id": document_id})
    return True
