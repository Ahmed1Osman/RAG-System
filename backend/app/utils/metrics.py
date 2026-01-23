"""
Custom metrics calculations and utilities.

Provides functions for computing performance metrics
and statistics for the RAG system.
"""

import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class TimingMetrics:
    """Container for timing-related metrics."""
    
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    
    def stop(self) -> float:
        """Stop timing and return elapsed milliseconds."""
        self.end_time = time.time()
        return self.elapsed_ms
    
    @property
    def elapsed_ms(self) -> float:
        """Get elapsed time in milliseconds."""
        end = self.end_time or time.time()
        return (end - self.start_time) * 1000


@dataclass
class PerformanceStats:
    """Aggregated performance statistics."""
    
    count: int = 0
    total_time_ms: float = 0
    min_time_ms: float = float('inf')
    max_time_ms: float = 0
    
    def add(self, time_ms: float) -> None:
        """Add a timing sample."""
        self.count += 1
        self.total_time_ms += time_ms
        self.min_time_ms = min(self.min_time_ms, time_ms)
        self.max_time_ms = max(self.max_time_ms, time_ms)
    
    @property
    def average_ms(self) -> float:
        """Get average time in milliseconds."""
        return self.total_time_ms / self.count if self.count > 0 else 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "count": self.count,
            "average_ms": round(self.average_ms, 2),
            "min_ms": round(self.min_time_ms, 2) if self.count > 0 else 0,
            "max_ms": round(self.max_time_ms, 2),
            "total_ms": round(self.total_time_ms, 2),
        }


class MetricsCollector:
    """
    Collector for tracking various metrics.
    
    Tracks:
    - Request latencies
    - Error rates
    - Document processing stats
    - Query performance
    """

    def __init__(self) -> None:
        """Initialize metrics collector."""
        self._request_times: List[float] = []
        self._error_count: int = 0
        self._success_count: int = 0
        self._query_stats = PerformanceStats()
        self._embedding_stats = PerformanceStats()
        self._retrieval_stats = PerformanceStats()
        self._generation_stats = PerformanceStats()

    def record_request(self, latency_ms: float, success: bool = True) -> None:
        """
        Record a request metric.
        
        Args:
            latency_ms: Request latency in milliseconds
            success: Whether request was successful
        """
        self._request_times.append(latency_ms)
        if success:
            self._success_count += 1
        else:
            self._error_count += 1

    def record_query(self, latency_ms: float) -> None:
        """Record query latency."""
        self._query_stats.add(latency_ms)

    def record_embedding(self, latency_ms: float) -> None:
        """Record embedding generation latency."""
        self._embedding_stats.add(latency_ms)

    def record_retrieval(self, latency_ms: float) -> None:
        """Record document retrieval latency."""
        self._retrieval_stats.add(latency_ms)

    def record_generation(self, latency_ms: float) -> None:
        """Record LLM generation latency."""
        self._generation_stats.add(latency_ms)

    def get_percentile(self, percentile: float) -> float:
        """
        Get latency percentile.
        
        Args:
            percentile: Percentile to calculate (0-100)
            
        Returns:
            float: Latency at given percentile
        """
        if not self._request_times:
            return 0
        
        sorted_times = sorted(self._request_times)
        index = int(len(sorted_times) * percentile / 100)
        return sorted_times[min(index, len(sorted_times) - 1)]

    @property
    def error_rate(self) -> float:
        """Get error rate as percentage."""
        total = self._success_count + self._error_count
        return (self._error_count / total * 100) if total > 0 else 0

    def get_summary(self) -> Dict[str, Any]:
        """
        Get summary of all metrics.
        
        Returns:
            dict: Metrics summary
        """
        return {
            "requests": {
                "total": self._success_count + self._error_count,
                "successful": self._success_count,
                "failed": self._error_count,
                "error_rate_percent": round(self.error_rate, 2),
            },
            "latency": {
                "p50_ms": round(self.get_percentile(50), 2),
                "p95_ms": round(self.get_percentile(95), 2),
                "p99_ms": round(self.get_percentile(99), 2),
            },
            "query": self._query_stats.to_dict(),
            "embedding": self._embedding_stats.to_dict(),
            "retrieval": self._retrieval_stats.to_dict(),
            "generation": self._generation_stats.to_dict(),
        }

    def reset(self) -> None:
        """Reset all metrics."""
        self._request_times.clear()
        self._error_count = 0
        self._success_count = 0
        self._query_stats = PerformanceStats()
        self._embedding_stats = PerformanceStats()
        self._retrieval_stats = PerformanceStats()
        self._generation_stats = PerformanceStats()


def calculate_token_count(text: str, model: str = "gpt-4") -> int:
    """
    Estimate token count for text.
    
    Args:
        text: Input text
        model: Model name for tokenization
        
    Returns:
        int: Estimated token count
    """
    # Simple estimation: ~4 characters per token for English
    # This is a rough estimate; for accurate counts use tiktoken
    try:
        import tiktoken
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))
    except ImportError:
        # Fallback estimation
        return len(text) // 4


def compute_similarity_score(score: float, scale: str = "cosine") -> float:
    """
    Normalize similarity score to 0-1 range.
    
    Args:
        score: Raw similarity score
        scale: Type of similarity metric
        
    Returns:
        float: Normalized score (0-1)
    """
    if scale == "cosine":
        # Cosine similarity is already -1 to 1, normalize to 0-1
        return (score + 1) / 2
    elif scale == "euclidean":
        # Convert distance to similarity
        return 1 / (1 + score)
    else:
        return max(0, min(1, score))


def compute_retrieval_metrics(
    retrieved_ids: List[str],
    relevant_ids: List[str],
) -> Dict[str, float]:
    """
    Compute retrieval metrics (precision, recall, F1).
    
    Args:
        retrieved_ids: IDs of retrieved documents
        relevant_ids: IDs of relevant documents (ground truth)
        
    Returns:
        dict: Retrieval metrics
    """
    if not retrieved_ids or not relevant_ids:
        return {"precision": 0, "recall": 0, "f1": 0}
    
    retrieved_set = set(retrieved_ids)
    relevant_set = set(relevant_ids)
    
    true_positives = len(retrieved_set & relevant_set)
    
    precision = true_positives / len(retrieved_ids) if retrieved_ids else 0
    recall = true_positives / len(relevant_ids) if relevant_ids else 0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0
    
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "true_positives": true_positives,
        "retrieved_count": len(retrieved_ids),
        "relevant_count": len(relevant_ids),
    }


# Global metrics collector
_metrics_collector: Optional[MetricsCollector] = None


def get_metrics_collector() -> MetricsCollector:
    """
    Get global metrics collector instance.
    
    Returns:
        MetricsCollector: Singleton metrics collector
    """
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector
