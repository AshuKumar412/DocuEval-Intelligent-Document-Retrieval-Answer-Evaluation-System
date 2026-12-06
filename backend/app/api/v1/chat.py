"""AI Assistant chat endpoints."""

import time
from dataclasses import asdict
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.citations.verifier import (
    INSUFFICIENT_EVIDENCE_MESSAGE,
    assess_evidence_sufficiency,
    classify_answer_claims,
    verify_citations,
)
from app.core.auth import get_current_user
from app.core.config import get_settings
from app.database.session import get_db
from app.llm.ollama_client import (
    ModelNotInstalledError,
    OllamaError,
    OllamaInvalidResponseError,
    OllamaTimeoutError,
    OllamaUnavailableError,
    get_ollama_service,
)
from app.models.db_models import ChatMessage, ChatSession, Document, User
from app.retrieval.retriever import VALID_STRATEGIES, retrieve
from app.schemas.chat import (
    ChatAskRequest,
    ChatAskResponse,
    ChatMessageSchema,
    ChatSessionDetail,
    ChatSessionSummary,
    CitationSchema,
    ClaimSupportSchema,
)

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/ask", response_model=ChatAskResponse)
def ask_question(
    payload: ChatAskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.strategy not in VALID_STRATEGIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid strategy '{payload.strategy}'. Must be one of {', '.join(VALID_STRATEGIES)}.",
        )

    settings = get_settings()
    t_total = time.perf_counter()

    # Load or create chat session scoped to current_user
    session = None
    if payload.session_id:
        session = (
            db.query(ChatSession)
            .filter(ChatSession.id == payload.session_id, ChatSession.user_id == current_user.id)
            .first()
        )
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    else:
        title = payload.question.strip()[:80]
        session = ChatSession(
            user_id=current_user.id,
            title=title,
            retrieval_strategy=payload.strategy,
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    # Save user message
    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=payload.question,
        retrieval_strategy=payload.strategy,
    )
    db.add(user_msg)
    db.commit()

    # Scope retrieval strictly to documents owned by current_user
    owned_doc_ids = [
        row[0]
        for row in db.query(Document.id)
        .filter(Document.user_id == current_user.id, Document.status == "COMPLETED")
        .all()
    ]
    if payload.document_ids is not None:
        allowed = set(owned_doc_ids)
        scoped_doc_ids = [d for d in payload.document_ids if d in allowed]
    else:
        scoped_doc_ids = owned_doc_ids

    # 1. Retrieve relevant chunks
    if scoped_doc_ids:
        ret_out = retrieve(
            db=db,
            query=payload.question,
            strategy=payload.strategy,
            top_k=payload.top_k,
            document_ids=scoped_doc_ids,
        )
        ret_results = ret_out.results
        ret_latency_ms = ret_out.latency_ms
    else:
        ret_results = []
        ret_latency_ms = 0.0

    # 2. Verify citations from backend chunks
    citations = verify_citations(db, ret_results)
    citation_dicts = [asdict(c) for c in citations]

    # 3. Check evidence sufficiency
    sufficient, fallback_msg = assess_evidence_sufficiency(
        payload.question,
        ret_results,
        similarity_threshold=settings.SIMILARITY_THRESHOLD,
    )

    gen_latency_ms = 0.0
    model_used = payload.model or settings.OLLAMA_MODEL

    if not sufficient:
        answer_text = fallback_msg or INSUFFICIENT_EVIDENCE_MESSAGE
    else:
        ollama = get_ollama_service()
        try:
            gen_res = ollama.generate_answer(
                query=payload.question,
                chunks=ret_results,
                model=payload.model,
            )
            answer_text = gen_res.answer or INSUFFICIENT_EVIDENCE_MESSAGE
            gen_latency_ms = gen_res.latency_ms
            model_used = gen_res.model_used
        except OllamaUnavailableError as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
        except ModelNotInstalledError as exc:
            raise HTTPException(status_code=status.HTTP_424_FAILED_DEPENDENCY, detail=str(exc))
        except OllamaTimeoutError as exc:
            raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc))
        except OllamaInvalidResponseError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
        except OllamaError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))

    claim_support = classify_answer_claims(answer_text, citations) if sufficient else []
    total_ms = round((time.perf_counter() - t_total) * 1000.0, 2)

    assistant_msg = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=answer_text,
        retrieval_strategy=payload.strategy,
        evidence_sufficient=sufficient,
        citations=citation_dicts,
        latency_ms=total_ms,
        model_used=model_used if sufficient else None,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return ChatAskResponse(
        session_id=session.id,
        message_id=assistant_msg.id,
        question=payload.question,
        answer=answer_text,
        evidence_sufficient=sufficient,
        citations=[CitationSchema(**c) for c in citation_dicts],
        claim_support=[ClaimSupportSchema(**asdict(cs)) for cs in claim_support],
        retrieval_strategy=payload.strategy,
        retrieval_latency_ms=ret_latency_ms,
        generation_latency_ms=gen_latency_ms,
        total_latency_ms=total_ms,
        model_used=model_used if sufficient else None,
    )


@router.get("/history", response_model=List[ChatSessionSummary])
def get_chat_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )


@router.get("/{session_id}", response_model=ChatSessionDetail)
def get_chat_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(ChatSession)
        .filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return ChatSessionDetail(
        id=session.id,
        title=session.title,
        retrieval_strategy=session.retrieval_strategy,
        messages=[ChatMessageSchema.model_validate(m) for m in messages],
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


@router.delete("/{session_id}")
def delete_chat_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(ChatSession)
        .filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    db.delete(session)
    db.commit()
    return {"status": "deleted", "session_id": session_id}
