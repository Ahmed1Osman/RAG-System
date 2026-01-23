"""
RAG-specific tests.

Tests for RAG pipeline components and integration.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock


class TestRAGPipeline:
    """Tests for the complete RAG pipeline."""
    
    @pytest.mark.asyncio
    async def test_end_to_end_query(
        self,
        mock_embedding_service,
        mock_llm_service,
        mock_vector_store,
        sample_chat_request,
    ):
        """Test complete RAG query flow."""
        from app.services.rag_service import RAGService
        
        # Setup mocks
        mock_llm_service.generate = AsyncMock(
            return_value="Based on the documents, the main technical skills include Python and Machine Learning."
        )
        
        rag_service = RAGService(
            embedding_service=mock_embedding_service,
            llm_service=mock_llm_service,
            vector_store=mock_vector_store,
        )
        
        response = await rag_service.query(
            question=sample_chat_request["message"],
            top_k=sample_chat_request["top_k"],
            temperature=sample_chat_request["temperature"],
            include_sources=sample_chat_request["include_sources"],
        )
        
        # Verify embedding was generated for query
        mock_embedding_service.embed_text.assert_called_once()
        
        # Verify vector store was queried
        mock_vector_store.query_with_scores.assert_called_once()
        
        # Verify response structure
        assert response.message is not None
        assert len(response.message) > 0
        assert response.sources is not None
    
    @pytest.mark.asyncio
    async def test_query_with_no_results(
        self,
        mock_embedding_service,
        mock_llm_service,
    ):
        """Test RAG query when no documents are found."""
        from app.services.rag_service import RAGService
        
        # Mock vector store to return no results
        empty_vector_store = MagicMock()
        empty_vector_store.query_with_scores.return_value = []
        
        mock_llm_service.generate = AsyncMock(
            return_value="I don't have enough information to answer that question."
        )
        
        rag_service = RAGService(
            embedding_service=mock_embedding_service,
            llm_service=mock_llm_service,
            vector_store=empty_vector_store,
        )
        
        response = await rag_service.query(
            question="What is the meaning of life?",
            top_k=5,
        )
        
        assert response.message is not None
        # Sources should be empty when no documents found
        assert len(response.sources) == 0


class TestContextBuilding:
    """Tests for context building from retrieved documents."""
    
    def test_build_context_from_documents(
        self,
        mock_embedding_service,
        mock_llm_service,
        mock_vector_store,
    ):
        """Test building context string from retrieved documents."""
        from app.services.rag_service import RAGService
        
        rag_service = RAGService(
            embedding_service=mock_embedding_service,
            llm_service=mock_llm_service,
            vector_store=mock_vector_store,
        )
        
        retrieved_docs = [
            ("Document 1 content", 0.95, {"title": "Doc 1", "page": 1}),
            ("Document 2 content", 0.85, {"title": "Doc 2", "page": 2}),
        ]
        
        context, sources = rag_service._build_context(retrieved_docs)
        
        assert "Document 1 content" in context
        assert "Document 2 content" in context
        assert len(sources) == 2
        assert sources[0].similarity_score == 0.95
    
    def test_build_context_empty_documents(
        self,
        mock_embedding_service,
        mock_llm_service,
        mock_vector_store,
    ):
        """Test building context with no documents."""
        from app.services.rag_service import RAGService
        
        rag_service = RAGService(
            embedding_service=mock_embedding_service,
            llm_service=mock_llm_service,
            vector_store=mock_vector_store,
        )
        
        context, sources = rag_service._build_context([])
        
        assert context == ""
        assert sources == []


class TestDocumentProcessing:
    """Tests for document processing pipeline."""
    
    def test_chunk_metadata_preservation(self, sample_chunks):
        """Test that chunk metadata is preserved during processing."""
        for chunk in sample_chunks:
            assert "chunk_index" in chunk
            assert "metadata" in chunk
            assert "page" in chunk["metadata"]
    
    def test_chunk_content_not_empty(self, sample_chunks):
        """Test that chunks have non-empty content."""
        for chunk in sample_chunks:
            assert len(chunk["content"]) > 0
            assert chunk["content"].strip() != ""


class TestEvaluationMetrics:
    """Tests for RAGAS evaluation metrics."""
    
    @pytest.mark.asyncio
    async def test_evaluation_returns_metrics(self):
        """Test that evaluation returns all RAGAS metrics."""
        from app.services.evaluation_service import EvaluationService
        
        service = EvaluationService()
        
        result = await service.evaluate_response(
            query="What are the skills?",
            response="The main skills include Python and ML.",
            contexts=["Skills: Python, Machine Learning, FastAPI"],
        )
        
        assert result.metrics is not None
        assert result.metrics.faithfulness is not None or result.metrics.answer_relevancy is not None
    
    def test_compute_summary(self):
        """Test computing evaluation summary."""
        from app.services.evaluation_service import EvaluationService
        from app.schemas.metrics import EvaluationResponse, RAGASMetrics
        from uuid import uuid4
        from datetime import datetime
        
        service = EvaluationService()
        
        evaluations = [
            EvaluationResponse(
                id=uuid4(),
                query="Q1",
                response="R1",
                metrics=RAGASMetrics(
                    faithfulness=0.8,
                    answer_relevancy=0.9,
                    context_precision=0.7,
                    context_recall=0.85,
                ),
                created_at=datetime.utcnow(),
            ),
            EvaluationResponse(
                id=uuid4(),
                query="Q2",
                response="R2",
                metrics=RAGASMetrics(
                    faithfulness=0.9,
                    answer_relevancy=0.85,
                    context_precision=0.8,
                    context_recall=0.9,
                ),
                created_at=datetime.utcnow(),
            ),
        ]
        
        summary = service.compute_summary(evaluations)
        
        assert summary.total_evaluations == 2
        assert summary.average_faithfulness == 0.85
        assert summary.average_answer_relevancy == 0.875


class TestQueryProcessing:
    """Tests for query processing."""
    
    def test_query_embedding_dimension(self, mock_embedding_service):
        """Test that query embedding has correct dimension."""
        embedding = mock_embedding_service.embed_text("test query")
        assert len(embedding) == 384
    
    @pytest.mark.asyncio
    async def test_query_with_history(
        self,
        mock_embedding_service,
        mock_llm_service,
        mock_vector_store,
    ):
        """Test RAG query with conversation history."""
        from app.services.rag_service import RAGService
        
        mock_llm_service.generate = AsyncMock(
            return_value="Follow-up response based on history."
        )
        
        rag_service = RAGService(
            embedding_service=mock_embedding_service,
            llm_service=mock_llm_service,
            vector_store=mock_vector_store,
        )
        
        history = [
            {"role": "user", "content": "What are the skills?"},
            {"role": "assistant", "content": "The skills include Python and ML."},
        ]
        
        response = await rag_service.query(
            question="Tell me more about Python experience.",
            history=history,
        )
        
        assert response.message is not None
