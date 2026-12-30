"""
Metrics and evaluation API endpoints.

Provides endpoints for system metrics, RAGAS evaluation,
and performance monitoring.
"""

from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_evaluation_service_dep, get_rag_service, get_vector_store_dep
from app.core.logging import get_logger
from app.db import models
from app.db.vector_store import VectorStore
from app.schemas.metrics import (
    EvaluationRequest,
    EvaluationResponse,
    EvaluationSummary,
    MetricsDashboard,
    PerformanceMetrics,
    SystemMetrics,
)
from app.services.evaluation_service import EvaluationService
from app.services.rag_service import RAGService
from app.utils.metrics import get_metrics_collector

logger = get_logger(__name__)
router = APIRouter(prefix="/metrics", tags=["Metrics"])


@router.get("/system", response_model=SystemMetrics)
async def get_system_metrics(
    db: Session = Depends(get_db),
    vector_store: VectorStore = Depends(get_vector_store_dep),
) -> SystemMetrics:
    """
    Get system-level metrics.
    
    Returns counts and statistics about documents, chunks,
    chat sessions, and vector store.
    
    Args:
        db: Database session
        vector_store: Vector store
        
    Returns:
        SystemMetrics: System statistics
    """
    # Count documents
    total_documents = db.query(models.Document).count()
    
    # Count chunks
    total_chunks = db.query(models.DocumentChunk).count()
    
    # Count embeddings in vector store
    total_embeddings = vector_store.count()
    
    # Count chat sessions
    total_sessions = db.query(models.ChatSession).count()
    
    # Count messages
    total_messages = db.query(models.ChatMessage).count()
    
    # Calculate average response time from recent messages
    recent_messages = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.role == "assistant")
        .filter(models.ChatMessage.metrics.isnot(None))
        .order_by(models.ChatMessage.created_at.desc())
        .limit(100)
        .all()
    )
    
    response_times = [
        msg.metrics.get("latency_ms", 0)
        for msg in recent_messages
        if msg.metrics and "latency_ms" in msg.metrics
    ]
    
    avg_response_time = (
        sum(response_times) / len(response_times)
        if response_times else None
    )
    
    return SystemMetrics(
        total_documents=total_documents,
        total_chunks=total_chunks,
        total_embeddings=total_embeddings,
        total_chat_sessions=total_sessions,
        total_messages=total_messages,
        average_response_time_ms=avg_response_time,
    )


@router.post("/evaluate", response_model=EvaluationResponse)
async def evaluate_response(
    request: EvaluationRequest,
    evaluation_service: EvaluationService = Depends(get_evaluation_service_dep),
    db: Session = Depends(get_db),
) -> EvaluationResponse:
    """
    Evaluate a RAG response using RAGAS metrics.
    
    Computes:
    - Faithfulness: How factually accurate is the response
    - Answer Relevancy: How relevant is the answer
    - Context Precision: How precise is the context
    - Context Recall: How complete is the context
    
    Args:
        request: Evaluation request with query, response, and contexts
        evaluation_service: Evaluation service
        db: Database session
        
    Returns:
        EvaluationResponse: Evaluation results with RAGAS metrics
    """
    logger.info(f"Evaluating response for query: {request.query[:50]}...")
    
    try:
        result = await evaluation_service.evaluate_response(
            query=request.query,
            response=request.response,
            contexts=request.contexts,
            ground_truth=request.ground_truth,
        )
        
        # Nothing was measured, so there is nothing to store
        if result.status == "unavailable":
            return result
        
        # Store evaluation result
        db_evaluation = models.EvaluationResult(
            id=result.id,
            query=request.query,
            response=request.response,
            contexts=request.contexts,
            ground_truth=request.ground_truth,
            faithfulness=result.metrics.faithfulness,
            answer_relevancy=result.metrics.answer_relevancy,
            context_precision=result.metrics.context_precision,
            context_recall=result.metrics.context_recall,
        )
        db.add(db_evaluation)
        db.commit()
        
        return result
        
    except Exception as e:
        logger.error(f"Evaluation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Evaluation failed: {str(e)}",
        )


@router.get("/evaluations", response_model=List[EvaluationResponse])
async def list_evaluations(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
) -> List[EvaluationResponse]:
    """
    List recent evaluation results.
    
    Args:
        skip: Number of results to skip
        limit: Maximum results to return
        db: Database session
        
    Returns:
        List[EvaluationResponse]: Evaluation results
    """
    evaluations = (
        db.query(models.EvaluationResult)
        .order_by(models.EvaluationResult.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    
    return [
        EvaluationResponse(
            id=eval.id,
            query=eval.query,
            response=eval.response,
            metrics={
                "faithfulness": eval.faithfulness,
                "answer_relevancy": eval.answer_relevancy,
                "context_precision": eval.context_precision,
                "context_recall": eval.context_recall,
            },
            latency_ms=eval.latency_ms,
            num_tokens=eval.num_tokens,
            created_at=eval.created_at,
        )
        for eval in evaluations
    ]


@router.get("/evaluations/summary", response_model=EvaluationSummary)
async def get_evaluation_summary(
    days: int = 30,
    db: Session = Depends(get_db),
) -> EvaluationSummary:
    """
    Get summary of evaluation metrics over a time period.
    
    Args:
        days: Number of days to include
        db: Database session
        
    Returns:
        EvaluationSummary: Aggregated metrics
    """
    start_date = datetime.utcnow() - timedelta(days=days)
    
    evaluations = (
        db.query(models.EvaluationResult)
        .filter(models.EvaluationResult.created_at >= start_date)
        .all()
    )
    
    if not evaluations:
        return EvaluationSummary(
            total_evaluations=0,
            period_start=start_date,
            period_end=datetime.utcnow(),
        )
    
    # Calculate averages
    faithfulness_scores = [e.faithfulness for e in evaluations if e.faithfulness is not None]
    relevancy_scores = [e.answer_relevancy for e in evaluations if e.answer_relevancy is not None]
    precision_scores = [e.context_precision for e in evaluations if e.context_precision is not None]
    recall_scores = [e.context_recall for e in evaluations if e.context_recall is not None]
    latencies = [e.latency_ms for e in evaluations if e.latency_ms]
    
    return EvaluationSummary(
        total_evaluations=len(evaluations),
        average_faithfulness=(
            sum(faithfulness_scores) / len(faithfulness_scores)
            if faithfulness_scores else None
        ),
        average_answer_relevancy=(
            sum(relevancy_scores) / len(relevancy_scores)
            if relevancy_scores else None
        ),
        average_context_precision=(
            sum(precision_scores) / len(precision_scores)
            if precision_scores else None
        ),
        average_context_recall=(
            sum(recall_scores) / len(recall_scores)
            if recall_scores else None
        ),
        average_latency_ms=(
            sum(latencies) / len(latencies)
            if latencies else None
        ),
        period_start=start_date,
        period_end=datetime.utcnow(),
    )


@router.get("/performance", response_model=List[PerformanceMetrics])
async def get_performance_history(
    hours: int = 24,
    db: Session = Depends(get_db),
) -> List[PerformanceMetrics]:
    """
    Get performance metrics history.
    
    Args:
        hours: Number of hours of history
        db: Database session
        
    Returns:
        List[PerformanceMetrics]: Hourly performance metrics
    """
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    # Get messages grouped by hour
    messages = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.created_at >= start_time)
        .filter(models.ChatMessage.role == "assistant")
        .all()
    )
    
    # Group by hour
    hourly_metrics = {}
    for msg in messages:
        hour_key = msg.created_at.replace(minute=0, second=0, microsecond=0)
        if hour_key not in hourly_metrics:
            hourly_metrics[hour_key] = {
                "latencies": [],
                "count": 0,
                "errors": 0,
            }
        
        hourly_metrics[hour_key]["count"] += 1
        if msg.metrics and "latency_ms" in msg.metrics:
            hourly_metrics[hour_key]["latencies"].append(msg.metrics["latency_ms"])
    
    # Build response
    result = []
    for hour, data in sorted(hourly_metrics.items()):
        latencies = data["latencies"]
        
        if latencies:
            sorted_latencies = sorted(latencies)
            p95_idx = int(len(sorted_latencies) * 0.95)
            p99_idx = int(len(sorted_latencies) * 0.99)
            
            avg_latency = sum(latencies) / len(latencies)
            p95_latency = sorted_latencies[min(p95_idx, len(sorted_latencies) - 1)]
            p99_latency = sorted_latencies[min(p99_idx, len(sorted_latencies) - 1)]
        else:
            avg_latency = 0
            p95_latency = 0
            p99_latency = 0
        
        result.append(PerformanceMetrics(
            timestamp=hour,
            requests_per_minute=data["count"] / 60,
            average_latency_ms=avg_latency,
            p95_latency_ms=p95_latency,
            p99_latency_ms=p99_latency,
            error_rate=data["errors"] / data["count"] if data["count"] > 0 else 0,
            cache_hit_rate=0,  # TODO: Implement cache tracking
        ))
    
    return result


@router.get("/dashboard", response_model=MetricsDashboard)
async def get_metrics_dashboard(
    db: Session = Depends(get_db),
    vector_store: VectorStore = Depends(get_vector_store_dep),
    evaluation_service: EvaluationService = Depends(get_evaluation_service_dep),
) -> MetricsDashboard:
    """
    Get complete metrics dashboard data.
    
    Combines system metrics, evaluation summary, and performance history.
    
    Args:
        db: Database session
        vector_store: Vector store
        evaluation_service: Evaluation service
        
    Returns:
        MetricsDashboard: Complete dashboard data
    """
    # Get system metrics
    system_metrics = await get_system_metrics(db, vector_store)
    
    # Get evaluation summary
    evaluation_summary = await get_evaluation_summary(days=30, db=db)
    
    # Get performance history
    performance_history = await get_performance_history(hours=24, db=db)
    
    # Get recent evaluations
    recent_evaluations = await list_evaluations(skip=0, limit=10, db=db)
    
    return MetricsDashboard(
        system_metrics=system_metrics,
        evaluation_summary=evaluation_summary,
        performance_history=performance_history,
        recent_evaluations=recent_evaluations,
    )


@router.get("/rag-stats")
async def get_rag_stats(
    rag_service: RAGService = Depends(get_rag_service),
) -> dict:
    """
    Get RAG service statistics.
    
    Args:
        rag_service: RAG service
        
    Returns:
        dict: RAG service stats
    """
    return rag_service.get_stats()
