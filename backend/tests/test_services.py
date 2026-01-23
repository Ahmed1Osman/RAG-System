"""
Service tests.

Tests for RAG Portfolio backend services.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch


class TestEmbeddingService:
    """Tests for the embedding service."""
    
    def test_embed_text_returns_list(self, mock_embedding_service):
        """Test that embed_text returns a list of floats."""
        result = mock_embedding_service.embed_text("test text")
        
        assert isinstance(result, list)
        assert len(result) == 384
        assert all(isinstance(x, float) for x in result)
    
    def test_embed_texts_returns_list_of_lists(self, mock_embedding_service):
        """Test that embed_texts returns a list of embedding lists."""
        result = mock_embedding_service.embed_texts(["text 1", "text 2"])
        
        assert isinstance(result, list)
        assert len(result[0]) == 384


class TestTextSplitter:
    """Tests for the text splitter."""
    
    def test_split_text_creates_chunks(self, sample_pdf_content):
        """Test that text splitting creates chunks."""
        from app.utils.text_splitter import TextSplitter
        
        splitter = TextSplitter(chunk_size=200, chunk_overlap=50)
        chunks = splitter.split_text(sample_pdf_content)
        
        assert len(chunks) > 0
        assert all(len(chunk.content) <= 250 for chunk in chunks)  # Allow some overflow
    
    def test_split_text_preserves_content(self, sample_pdf_content):
        """Test that splitting preserves all content."""
        from app.utils.text_splitter import TextSplitter
        
        splitter = TextSplitter(chunk_size=500, chunk_overlap=100)
        chunks = splitter.split_text(sample_pdf_content)
        
        # Check that key content is preserved
        all_content = " ".join(chunk.content for chunk in chunks)
        assert "Python" in all_content
        assert "Machine Learning" in all_content
    
    def test_empty_text_returns_empty_list(self):
        """Test that empty text returns empty list."""
        from app.utils.text_splitter import TextSplitter
        
        splitter = TextSplitter()
        chunks = splitter.split_text("")
        
        assert chunks == []


class TestPDFProcessor:
    """Tests for the PDF processor."""
    
    def test_clean_text_removes_extra_whitespace(self):
        """Test that text cleaning removes extra whitespace."""
        from app.utils.pdf_processor import PDFProcessor
        
        processor = PDFProcessor()
        text = "Hello    world\n\n\n\n\ntest"
        cleaned = processor._clean_text(text)
        
        assert "    " not in cleaned
        assert "\n\n\n" not in cleaned
    
    def test_process_nonexistent_file_raises_error(self):
        """Test that processing non-existent file raises error."""
        from app.utils.pdf_processor import PDFProcessor
        
        processor = PDFProcessor()
        
        with pytest.raises(FileNotFoundError):
            processor.process_file("/nonexistent/file.pdf")
    
    def test_process_non_pdf_raises_error(self, tmp_path):
        """Test that processing non-PDF file raises error."""
        from app.utils.pdf_processor import PDFProcessor
        
        # Create a non-PDF file
        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")
        
        processor = PDFProcessor()
        
        with pytest.raises(ValueError):
            processor.process_file(str(test_file))


class TestVectorStore:
    """Tests for the vector store."""
    
    def test_add_documents(self, mock_vector_store):
        """Test adding documents to vector store."""
        result = mock_vector_store.add_documents(
            documents=["doc1", "doc2"],
            embeddings=[[0.1] * 384, [0.2] * 384],
            metadatas=[{"id": "1"}, {"id": "2"}],
        )
        
        assert result == ["doc-1", "doc-2"]
    
    def test_query_with_scores(self, mock_vector_store):
        """Test querying vector store returns results with scores."""
        results = mock_vector_store.query_with_scores(
            query_embedding=[0.1] * 384,
            n_results=5,
        )
        
        assert len(results) > 0
        assert results[0][1] == 0.9  # Score


class TestRAGService:
    """Tests for the RAG service."""
    
    @pytest.mark.asyncio
    async def test_query_returns_response(
        self,
        mock_embedding_service,
        mock_llm_service,
        mock_vector_store,
    ):
        """Test that RAG query returns a response."""
        from app.services.rag_service import RAGService
        from app.schemas.chat import ChatResponse
        
        # Create RAG service with mocks
        rag_service = RAGService(
            embedding_service=mock_embedding_service,
            llm_service=mock_llm_service,
            vector_store=mock_vector_store,
        )
        
        # Mock the async generate method
        rag_service.llm_service.generate = AsyncMock(
            return_value="Test response"
        )
        
        response = await rag_service.query(
            question="What are the skills?",
            top_k=5,
        )
        
        assert isinstance(response, ChatResponse)
        assert response.message == "Test response"
        assert response.session_id is not None
    
    @pytest.mark.asyncio
    async def test_add_documents(
        self,
        mock_embedding_service,
        mock_llm_service,
        mock_vector_store,
    ):
        """Test adding documents through RAG service."""
        from app.services.rag_service import RAGService
        
        rag_service = RAGService(
            embedding_service=mock_embedding_service,
            llm_service=mock_llm_service,
            vector_store=mock_vector_store,
        )
        
        doc_ids = await rag_service.add_documents(
            documents=["Document 1", "Document 2"],
            metadatas=[{"id": "1"}, {"id": "2"}],
        )
        
        assert len(doc_ids) == 2


class TestMetricsCollector:
    """Tests for the metrics collector."""
    
    def test_record_request(self):
        """Test recording request metrics."""
        from app.utils.metrics import MetricsCollector
        
        collector = MetricsCollector()
        collector.record_request(100.0, success=True)
        collector.record_request(150.0, success=True)
        collector.record_request(200.0, success=False)
        
        summary = collector.get_summary()
        
        assert summary["requests"]["total"] == 3
        assert summary["requests"]["successful"] == 2
        assert summary["requests"]["failed"] == 1
    
    def test_percentile_calculation(self):
        """Test latency percentile calculation."""
        from app.utils.metrics import MetricsCollector
        
        collector = MetricsCollector()
        
        # Add 100 requests with increasing latency
        for i in range(100):
            collector.record_request(float(i), success=True)
        
        p50 = collector.get_percentile(50)
        p95 = collector.get_percentile(95)
        p99 = collector.get_percentile(99)
        
        assert p50 < p95 < p99
