"""Database ORM models for DocuEval."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    Index,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=new_uuid)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Document(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_type = Column(String(20), nullable=False)  # pdf, docx, txt
    mime_type = Column(String(100), nullable=True)
    file_size = Column(Integer, nullable=False, default=0)
    file_hash = Column(String(64), nullable=False, unique=True, index=True)
    page_count = Column(Integer, nullable=True)
    chunk_count = Column(Integer, nullable=False, default=0)
    simple_chunk_count = Column(Integer, nullable=False, default=0)
    semantic_chunk_count = Column(Integer, nullable=False, default=0)
    status = Column(String(32), nullable=False, default="UPLOADED", index=True)
    error_message = Column(Text, nullable=True)
    doc_metadata = Column(JSON, nullable=True)
    uploaded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(String(64), primary_key=True)  # Stable chunk ID: <doc_id>_<strategy>_<idx>
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    document_name = Column(String(255), nullable=False)
    file_hash = Column(String(64), nullable=False)
    chunking_strategy = Column(String(32), nullable=False, index=True)  # simple | semantic
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, nullable=True)
    page_range = Column(String(32), nullable=True)
    text = Column(Text, nullable=False)
    char_count = Column(Integer, nullable=False, default=0)
    chunk_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    document = relationship("Document", back_populates="chunks")

    __table_args__ = (
        Index("ix_chunk_doc_strategy", "document_id", "chunking_strategy"),
    )


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    title = Column(String(255), nullable=False, default="New Conversation")
    retrieval_strategy = Column(String(32), nullable=False, default="hybrid_rerank")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, default=new_uuid)
    session_id = Column(String(36), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    retrieval_strategy = Column(String(32), nullable=True)
    evidence_sufficient = Column(Boolean, nullable=True)
    citations = Column(JSON, nullable=True)
    latency_ms = Column(Float, nullable=True)
    model_used = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("ChatSession", back_populates="messages")


class EvaluationDataset(Base):
    __tablename__ = "evaluation_datasets"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    question_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    questions = relationship("EvaluationQuestion", back_populates="dataset", cascade="all, delete-orphan")
    evaluation_runs = relationship("EvaluationRun", back_populates="dataset", cascade="all, delete-orphan")


class EvaluationQuestion(Base):
    __tablename__ = "evaluation_questions"

    id = Column(String(36), primary_key=True, default=new_uuid)
    dataset_id = Column(String(36), ForeignKey("evaluation_datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    question = Column(Text, nullable=False)
    expected_answer = Column(Text, nullable=False)
    expected_source = Column(String(255), nullable=True)
    expected_sources = Column(JSON, nullable=True)  # List of relevant document names
    expected_pages = Column(JSON, nullable=True)    # List of relevant page numbers
    relevant_chunk_ids = Column(JSON, nullable=True)
    reference_text = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    dataset = relationship("EvaluationDataset", back_populates="questions")


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    dataset_id = Column(String(36), ForeignKey("evaluation_datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    retrieval_strategy = Column(String(32), nullable=False)
    top_k = Column(Integer, nullable=False, default=5)
    evaluate_answers = Column(Boolean, nullable=False, default=True)
    status = Column(String(32), nullable=False, default="RUNNING", index=True)  # RUNNING | COMPLETED | FAILED
    regression_passed = Column(Boolean, nullable=True)
    regression_details = Column(JSON, nullable=True)

    # Aggregate metrics
    recall_at_1 = Column(Float, nullable=True)
    recall_at_3 = Column(Float, nullable=True)
    recall_at_5 = Column(Float, nullable=True)
    precision_at_1 = Column(Float, nullable=True)
    precision_at_3 = Column(Float, nullable=True)
    precision_at_5 = Column(Float, nullable=True)
    mrr = Column(Float, nullable=True)
    answer_correctness = Column(Float, nullable=True)
    faithfulness = Column(Float, nullable=True)
    avg_retrieval_latency_ms = Column(Float, nullable=True)
    avg_generation_latency_ms = Column(Float, nullable=True)
    total_questions = Column(Integer, nullable=False, default=0)
    passed_questions = Column(Integer, nullable=False, default=0)
    failed_questions = Column(Integer, nullable=False, default=0)

    config_snapshot = Column(JSON, nullable=True)
    model_info = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    execution_time_ms = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    dataset = relationship("EvaluationDataset", back_populates="evaluation_runs")
    results = relationship("EvaluationResult", back_populates="run", cascade="all, delete-orphan")


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id = Column(String(36), primary_key=True, default=new_uuid)
    run_id = Column(String(36), ForeignKey("evaluation_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(String(36), nullable=False)
    question_text = Column(Text, nullable=False)
    expected_answer = Column(Text, nullable=False)
    generated_answer = Column(Text, nullable=True)
    retrieved_sources = Column(JSON, nullable=True)
    retrieved_chunk_ids = Column(JSON, nullable=True)
    citations = Column(JSON, nullable=True)

    recall_at_1 = Column(Float, nullable=False, default=0.0)
    recall_at_3 = Column(Float, nullable=False, default=0.0)
    recall_at_5 = Column(Float, nullable=False, default=0.0)
    precision_at_1 = Column(Float, nullable=False, default=0.0)
    precision_at_3 = Column(Float, nullable=False, default=0.0)
    precision_at_5 = Column(Float, nullable=False, default=0.0)
    reciprocal_rank = Column(Float, nullable=False, default=0.0)
    answer_correctness = Column(Float, nullable=True)
    faithfulness = Column(Float, nullable=True)
    retrieval_latency_ms = Column(Float, nullable=False, default=0.0)
    generation_latency_ms = Column(Float, nullable=True)
    passed = Column(Boolean, nullable=False, default=False)
    evaluation_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    run = relationship("EvaluationRun", back_populates="results")


class BenchmarkRun(Base):
    __tablename__ = "benchmark_runs"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    dataset_id = Column(String(36), ForeignKey("evaluation_datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    strategies = Column(JSON, nullable=False)
    top_k = Column(Integer, nullable=False, default=5)
    evaluate_answers = Column(Boolean, nullable=False, default=True)
    status = Column(String(32), nullable=False, default="RUNNING")
    config_snapshot = Column(JSON, nullable=True)
    hardware_info = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    execution_time_ms = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    results = relationship("BenchmarkResult", back_populates="benchmark_run", cascade="all, delete-orphan")


class BenchmarkResult(Base):
    __tablename__ = "benchmark_results"

    id = Column(String(36), primary_key=True, default=new_uuid)
    benchmark_run_id = Column(String(36), ForeignKey("benchmark_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    evaluation_run_id = Column(String(36), nullable=True)
    strategy = Column(String(32), nullable=False)
    recall_at_1 = Column(Float, nullable=True)
    recall_at_3 = Column(Float, nullable=True)
    recall_at_5 = Column(Float, nullable=True)
    precision_at_1 = Column(Float, nullable=True)
    precision_at_3 = Column(Float, nullable=True)
    precision_at_5 = Column(Float, nullable=True)
    mrr = Column(Float, nullable=True)
    answer_correctness = Column(Float, nullable=True)
    faithfulness = Column(Float, nullable=True)
    avg_retrieval_latency_ms = Column(Float, nullable=True)
    avg_generation_latency_ms = Column(Float, nullable=True)
    regression_passed = Column(Boolean, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    benchmark_run = relationship("BenchmarkRun", back_populates="results")


class ApplicationSetting(Base):
    __tablename__ = "application_settings"

    key = Column(String(100), primary_key=True)
    value = Column(JSON, nullable=False)
    description = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class SystemEvent(Base):
    __tablename__ = "system_events"

    id = Column(String(36), primary_key=True, default=new_uuid)
    level = Column(String(20), nullable=False, index=True)  # INFO | WARNING | ERROR
    component = Column(String(64), nullable=False, index=True)
    message = Column(Text, nullable=False)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
