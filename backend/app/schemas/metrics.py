"""
Pydantic schemas for metrics and evaluation.
"""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class RAGASMetrics(BaseModel):
    """Schema for RAGAS evaluation metrics."""

    faithfulness: Optional[float] = Field(
        None, ge=0, le=1, description="Faithfulness score"
    )
    answer_relevancy: Optional[float] = Field(
        None, ge=0, le=1, description="Answer relevancy score"
    )
    context_precision: Optional[float] = Field(
        None, ge=0, le=1, description="Context precision score"
    )
    context_recall: Optional[float] = Field(
        None, ge=0, le=1, description="Context recall score"
    )

    @property
    def average_score(self) -> Optional[float]:
        """Calculate average of all available scores."""
        scores = [
            s
            for s in [
                self.faithfulness,
                self.answer_relevancy,
                self.context_precision,
                self.context_recall,
            ]
            if s is not None
        ]
        return sum(scores) / len(scores) if scores else None


class EvaluationRequest(BaseModel):
    """Schema for evaluation request."""

    query: str = Field(..., description="Query to evaluate")
    response: str = Field(..., description="Generated response")
    contexts: List[str] = Field(..., description="Retrieved contexts")
    ground_truth: Optional[str] = Field(None, description="Ground truth answer")


class EvaluationResponse(BaseModel):
    """Schema for evaluation response."""

    id: UUID
    query: str
    response: str
    metrics: RAGASMetrics
    status: Literal["completed", "unavailable"] = "completed"
    error: Optional[str] = Field(None, description="Why no scores were computed")
    latency_ms: Optional[int] = None
    num_tokens: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class EvaluationSummary(BaseModel):
    """Schema for evaluation summary across multiple queries."""

    total_evaluations: int
    average_faithfulness: Optional[float] = None
    average_answer_relevancy: Optional[float] = None
    average_context_precision: Optional[float] = None
    average_context_recall: Optional[float] = None
    average_latency_ms: Optional[float] = None
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None


class SystemMetrics(BaseModel):
    """Schema for system-level metrics."""

    total_documents: int = Field(0, description="Total documents in system")
    total_chunks: int = Field(0, description="Total document chunks")
    total_embeddings: int = Field(0, description="Total embeddings in vector store")
    total_chat_sessions: int = Field(0, description="Total chat sessions")
    total_messages: int = Field(0, description="Total chat messages")
    average_response_time_ms: Optional[float] = None
    vector_store_size_mb: Optional[float] = None


class PerformanceMetrics(BaseModel):
    """Schema for performance metrics over time."""

    timestamp: datetime
    requests_per_minute: float = Field(0)
    average_latency_ms: float = Field(0)
    p95_latency_ms: float = Field(0)
    p99_latency_ms: float = Field(0)
    error_rate: float = Field(0, ge=0, le=1)
    cache_hit_rate: float = Field(0, ge=0, le=1)


class MetricsDashboard(BaseModel):
    """Schema for complete metrics dashboard data."""

    system_metrics: SystemMetrics
    evaluation_summary: EvaluationSummary
    performance_history: List[PerformanceMetrics] = Field(default_factory=list)
    recent_evaluations: List[EvaluationResponse] = Field(default_factory=list)


class PipelineRunResponse(BaseModel):
    """Schema for pipeline run response."""

    id: UUID
    pipeline_name: str
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    documents_processed: int = Field(0)
    chunks_created: int = Field(0)
    embeddings_generated: int = Field(0)
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True


class PipelineRunListResponse(BaseModel):
    """Schema for pipeline run list response."""

    runs: List[PipelineRunResponse] = Field(default_factory=list)
    total_count: int = Field(0)


class PipelineStatus(BaseModel):
    """Schema for overall pipeline status."""

    ingestion: Dict[str, Any] = Field(default_factory=dict)
    embedding: Dict[str, Any] = Field(default_factory=dict)
    evaluation: Dict[str, Any] = Field(default_factory=dict)
    last_run: Optional[PipelineRunResponse] = None
