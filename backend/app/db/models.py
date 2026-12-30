"""
SQLAlchemy database models.

Defines the database schema for documents, chat history, and metrics.
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.db.base import Base


class Document(Base):
    """
    Document model for storing uploaded PDF documents.

    Attributes:
        id: Unique document identifier
        filename: Original filename of the uploaded document
        file_path: Path to the stored file
        file_size: Size of the file in bytes
        content_type: MIME type of the document
        title: Extracted or provided document title
        author: Document author if available
        num_pages: Number of pages in the document
        is_processed: Whether the document has been processed
        created_at: Document upload timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_size = Column(Integer, nullable=True)
    content_type = Column(String(100), default="application/pdf")
    title = Column(String(500), nullable=True)
    author = Column(String(255), nullable=True)
    num_pages = Column(Integer, nullable=True)
    is_processed = Column(Boolean, default=False)
    processing_error = Column(Text, nullable=True)
    doc_metadata = Column(JSONB, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    chunks = relationship(
        "DocumentChunk", back_populates="document", cascade="all, delete-orphan"
    )


class DocumentChunk(Base):
    """
    Document chunk model for storing text segments.

    Attributes:
        id: Unique chunk identifier
        document_id: Reference to parent document
        chunk_index: Position of chunk in the document
        content: Text content of the chunk
        embedding_id: Reference to ChromaDB embedding ID
        doc_metadata: Additional chunk metadata
    """

    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    start_page = Column(Integer, nullable=True)
    end_page = Column(Integer, nullable=True)
    embedding_id = Column(String(255), nullable=True)
    doc_metadata = Column(JSONB, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    document = relationship("Document", back_populates="chunks")


class ChatSession(Base):
    """
    Chat session model for grouping conversations.

    Attributes:
        id: Unique session identifier
        title: Session title (auto-generated or user-provided)
        is_active: Whether the session is currently active
        created_at: Session creation timestamp
        updated_at: Last activity timestamp
    """

    __tablename__ = "chat_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    title = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    doc_metadata = Column(JSONB, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    messages = relationship(
        "ChatMessage", back_populates="session", cascade="all, delete-orphan"
    )


class ChatMessage(Base):
    """
    Chat message model for storing conversation history.

    Attributes:
        id: Unique message identifier
        session_id: Reference to chat session
        role: Message role (user, assistant, system)
        content: Message content
        sources: Retrieved document sources
        metrics: Response metrics (latency, tokens, etc.)
    """

    __tablename__ = "chat_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    session_id = Column(
        UUID(as_uuid=True), ForeignKey("chat_sessions.id"), nullable=False
    )
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    sources = Column(JSONB, nullable=True)  # Retrieved document references
    metrics = Column(JSONB, nullable=True)  # Response metrics
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    session = relationship("ChatSession", back_populates="messages")


class EvaluationResult(Base):
    """
    Evaluation result model for storing RAGAS metrics.

    Attributes:
        id: Unique evaluation identifier
        query: The query that was evaluated
        response: The generated response
        contexts: Retrieved contexts used
        faithfulness: RAGAS faithfulness score
        answer_relevancy: RAGAS answer relevancy score
        context_precision: RAGAS context precision score
        context_recall: RAGAS context recall score
    """

    __tablename__ = "evaluation_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    query = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    contexts = Column(JSONB, nullable=True)
    ground_truth = Column(Text, nullable=True)

    # RAGAS Metrics
    faithfulness = Column(Float, nullable=True)
    answer_relevancy = Column(Float, nullable=True)
    context_precision = Column(Float, nullable=True)
    context_recall = Column(Float, nullable=True)

    # Additional metrics
    latency_ms = Column(Integer, nullable=True)
    num_tokens = Column(Integer, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    doc_metadata = Column(JSONB, nullable=True)


class PipelineRun(Base):
    """
    Pipeline run model for tracking data pipeline executions.

    Attributes:
        id: Unique run identifier
        pipeline_name: Name of the pipeline (ingestion, embedding, evaluation)
        status: Run status (pending, running, completed, failed)
        started_at: Pipeline start timestamp
        completed_at: Pipeline completion timestamp
        metrics: Pipeline execution metrics
        error: Error message if failed
    """

    __tablename__ = "pipeline_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    pipeline_name = Column(String(100), nullable=False)
    status = Column(
        String(20), default="pending"
    )  # pending, running, completed, failed
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Float, nullable=True)
    documents_processed = Column(Integer, default=0)
    chunks_created = Column(Integer, default=0)
    embeddings_generated = Column(Integer, default=0)
    error = Column(Text, nullable=True)
    doc_metadata = Column(JSONB, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
