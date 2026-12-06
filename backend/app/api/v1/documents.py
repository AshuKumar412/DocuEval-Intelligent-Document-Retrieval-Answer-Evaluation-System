"""Document management API endpoints."""

from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database.session import get_db
from app.ingestion.pipeline import (
    delete_document_and_data,
    process_document_background,
    save_uploaded_document,
)
from app.models.db_models import Document, DocumentChunk, User
from app.schemas.documents import (
    BatchUploadItemResult,
    BatchUploadResponse,
    DocumentListResponse,
    DocumentPreviewChunk,
    DocumentPreviewResponse,
    DocumentResponse,
    DocumentStatusResponse,
)

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    content = await file.read()
    try:
        doc = save_uploaded_document(
            db, file.filename or "", file.content_type, content, user_id=current_user.id
        )
    except FileExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    background_tasks.add_task(process_document_background, doc.id)
    return doc


@router.post("/upload/batch", response_model=BatchUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_batch(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results: List[BatchUploadItemResult] = []
    accepted = 0
    failed = 0

    for f in files:
        content = await f.read()
        fname = f.filename or "unknown"
        try:
            doc = save_uploaded_document(
                db, fname, f.content_type, content, user_id=current_user.id
            )
            background_tasks.add_task(process_document_background, doc.id)
            results.append(
                BatchUploadItemResult(
                    filename=fname,
                    status="accepted",
                    document_id=doc.id,
                    message="Uploaded and queued for processing",
                )
            )
            accepted += 1
        except FileExistsError as exc:
            results.append(BatchUploadItemResult(filename=fname, status="duplicate", message=str(exc)))
            failed += 1
        except ValueError as exc:
            results.append(BatchUploadItemResult(filename=fname, status="error", message=str(exc)))
            failed += 1

    return BatchUploadResponse(results=results, accepted_count=accepted, failed_count=failed)


@router.get("", response_model=DocumentListResponse)
def list_documents(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    file_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Document).filter(Document.user_id == current_user.id)
    if search:
        query = query.filter(Document.original_filename.ilike(f"%{search}%"))
    if status_filter:
        query = query.filter(Document.status == status_filter.upper())
    if file_type:
        query = query.filter(Document.file_type == file_type.lower())

    docs = query.order_by(Document.uploaded_at.desc()).all()
    return DocumentListResponse(documents=docs, total=len(docs))


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return doc


@router.get("/{document_id}/status", response_model=DocumentStatusResponse)
def get_document_status(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return DocumentStatusResponse(
        id=doc.id,
        status=doc.status,
        chunk_count=doc.chunk_count,
        simple_chunk_count=doc.simple_chunk_count,
        semantic_chunk_count=doc.semantic_chunk_count,
        error_message=doc.error_message,
        processed_at=doc.processed_at,
    )


@router.get("/{document_id}/preview", response_model=DocumentPreviewResponse)
def preview_document(
    document_id: str,
    strategy: str = Query(default="simple"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    chunks_q = (
        db.query(DocumentChunk)
        .filter(
            DocumentChunk.document_id == document_id,
            DocumentChunk.chunking_strategy == strategy,
        )
        .order_by(DocumentChunk.chunk_index.asc())
    )
    total = chunks_q.count()
    chunks = chunks_q.limit(limit).all()

    return DocumentPreviewResponse(
        id=doc.id,
        filename=doc.original_filename,
        file_type=doc.file_type,
        page_count=doc.page_count,
        status=doc.status,
        chunks=[
            DocumentPreviewChunk(
                id=c.id,
                chunk_index=c.chunk_index,
                chunking_strategy=c.chunking_strategy,
                page_number=c.page_number,
                page_range=c.page_range,
                text=c.text,
                char_count=c.char_count,
            )
            for c in chunks
        ],
        total_chunks=total,
    )


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    delete_document_and_data(document_id, db)
    return {"status": "deleted", "document_id": document_id}


@router.post("/{document_id}/reprocess", response_model=DocumentResponse)
def reprocess_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    doc.status = "UPLOADED"
    doc.error_message = None
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(process_document_background, doc.id)
    return doc
