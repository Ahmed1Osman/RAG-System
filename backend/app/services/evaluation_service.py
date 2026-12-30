"""
Evaluation service using RAGAS framework.

Provides evaluation metrics for RAG system performance
including faithfulness, relevancy, precision, and recall.
"""

from typing import Any, Dict, List, Optional
from uuid import uuid4
from datetime import datetime

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.metrics import EvaluationResponse, EvaluationSummary, RAGASMetrics

logger = get_logger(__name__)


class EvaluationService:
    """
    Service for evaluating RAG system performance.
    
    Uses RAGAS framework for computing:
    - Faithfulness: How factually accurate is the response
    - Answer Relevancy: How relevant is the answer to the question
    - Context Precision: How precise is the retrieved context
    - Context Recall: How complete is the retrieved context
    """

    def __init__(self) -> None:
        """Initialize the evaluation service."""
        self._ragas_available = False
        
        try:
            # Try to import RAGAS
            from ragas import evaluate
            from ragas.metrics import (
                answer_relevancy,
                context_precision,
                context_recall,
                faithfulness,
            )
            
            self._evaluate = evaluate
            self._faithfulness = faithfulness
            self._answer_relevancy = answer_relevancy
            self._context_precision = context_precision
            self._context_recall = context_recall
            self._ragas_available = True
            
            logger.info("RAGAS evaluation framework initialized")
        except ImportError:
            logger.warning(
                "RAGAS not available. Install with: pip install ragas. "
                "Evaluation will report scores as unavailable."
            )

    async def evaluate_response(
        self,
        query: str,
        response: str,
        contexts: List[str],
        ground_truth: Optional[str] = None,
    ) -> EvaluationResponse:
        """
        Evaluate a single RAG response.
        
        Args:
            query: The user query
            response: Generated response
            contexts: Retrieved context documents
            ground_truth: Optional ground truth answer
            
        Returns:
            EvaluationResponse: Evaluation results with metrics
        """
        metrics = RAGASMetrics()
        error: Optional[str] = None
        
        if self._ragas_available and (settings.OPENAI_API_KEY or settings.OPENROUTER_API_KEY):
            try:
                metrics = await self._evaluate_with_ragas(
                    query, response, contexts, ground_truth
                )
            except Exception as e:
                logger.error(f"RAGAS evaluation failed: {e}")
                error = "RAGAS evaluation failed. See the server logs for details."
            else:
                if metrics.average_score is None:
                    error = "RAGAS did not return any scores."
        elif not self._ragas_available:
            error = "RAGAS is not installed."
        else:
            error = "No OpenAI or OpenRouter API key is configured."
        
        # Never invent scores: when evaluation can't run, metrics stay empty.
        if error:
            logger.warning(f"Evaluation unavailable: {error}")
        
        return EvaluationResponse(
            id=uuid4(),
            query=query,
            response=response,
            metrics=metrics,
            status="unavailable" if error else "completed",
            error=error,
            created_at=datetime.utcnow(),
        )

    async def _evaluate_with_ragas(
        self,
        query: str,
        response: str,
        contexts: List[str],
        ground_truth: Optional[str] = None,
    ) -> RAGASMetrics:
        """
        Evaluate using RAGAS framework.
        
        Note: RAGAS requires OpenAI-compatible API for evaluation.
        We use OpenRouter's OpenAI-compatible endpoint.
        """
        import math
        import os
        
        from datasets import Dataset
        
        # Set OpenAI API to use OpenRouter for RAGAS evaluation
        if settings.OPENROUTER_API_KEY:
            os.environ["OPENAI_API_KEY"] = settings.OPENROUTER_API_KEY
            os.environ["OPENAI_BASE_URL"] = "https://openrouter.ai/api/v1"
        
        # Prepare data for RAGAS
        data = {
            "question": [query],
            "answer": [response],
            "contexts": [contexts],
        }
        
        metrics_to_evaluate = [self._faithfulness, self._answer_relevancy]
        
        # Context precision and recall both compare against a ground truth
        if ground_truth:
            data["ground_truth"] = [ground_truth]
            metrics_to_evaluate += [self._context_precision, self._context_recall]
        
        result = self._evaluate(
            Dataset.from_dict(data), metrics=metrics_to_evaluate
        )
        
        def score(name: str) -> Optional[float]:
            # RAGAS reports a metric it could not compute as NaN
            value = result.get(name)
            return None if value is None or math.isnan(value) else value
        
        return RAGASMetrics(
            faithfulness=score("faithfulness"),
            answer_relevancy=score("answer_relevancy"),
            context_precision=score("context_precision"),
            context_recall=score("context_recall"),
        )

    async def evaluate_batch(
        self,
        queries: List[str],
        responses: List[str],
        contexts_list: List[List[str]],
        ground_truths: Optional[List[str]] = None,
    ) -> List[EvaluationResponse]:
        """
        Evaluate a batch of RAG responses.
        
        Args:
            queries: List of queries
            responses: List of responses
            contexts_list: List of context lists
            ground_truths: Optional list of ground truths
            
        Returns:
            List[EvaluationResponse]: Evaluation results for each query
        """
        results = []
        
        for i, (query, response, contexts) in enumerate(
            zip(queries, responses, contexts_list)
        ):
            ground_truth = ground_truths[i] if ground_truths else None
            result = await self.evaluate_response(
                query, response, contexts, ground_truth
            )
            results.append(result)
        
        return results

    def compute_summary(
        self,
        evaluations: List[EvaluationResponse],
    ) -> EvaluationSummary:
        """
        Compute summary statistics from multiple evaluations.
        
        Args:
            evaluations: List of evaluation responses
            
        Returns:
            EvaluationSummary: Aggregated metrics
        """
        if not evaluations:
            return EvaluationSummary(total_evaluations=0)
        
        faithfulness_scores = [
            e.metrics.faithfulness for e in evaluations
            if e.metrics.faithfulness is not None
        ]
        relevancy_scores = [
            e.metrics.answer_relevancy for e in evaluations
            if e.metrics.answer_relevancy is not None
        ]
        precision_scores = [
            e.metrics.context_precision for e in evaluations
            if e.metrics.context_precision is not None
        ]
        recall_scores = [
            e.metrics.context_recall for e in evaluations
            if e.metrics.context_recall is not None
        ]
        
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
        )


# Singleton instance
_evaluation_service: Optional[EvaluationService] = None


def get_evaluation_service() -> EvaluationService:
    """
    Get the global evaluation service instance.
    
    Returns:
        EvaluationService: Singleton evaluation service
    """
    global _evaluation_service
    if _evaluation_service is None:
        _evaluation_service = EvaluationService()
    return _evaluation_service
