"""
Pytest configuration and fixtures.

Provides common fixtures for testing the RAG Portfolio backend.
"""

import os
import sys
from typing import Generator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

# Add app to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings
from app.db.base import Base
from app.api.deps import get_db
from app.main import app


@compiles(JSONB, "sqlite")
def compile_jsonb_for_sqlite(element, compiler, **kwargs):
    """The models use PostgreSQL's JSONB; SQLite stores it as JSON."""
    return "JSON"


# Test database URL (in-memory SQLite for testing)
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="session")
def engine():
    """Create test database engine."""
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(engine) -> Generator[Session, None, None]:
    """Create a fresh database session for each test."""
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """
    Create a test client with overridden dependencies.
    
    Uses the test database and mocked services.
    """
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    # Mock embedding service to avoid loading model
    mock_embedding_service = MagicMock()
    mock_embedding_service.embed_text.return_value = [0.1] * 384
    mock_embedding_service.embed_texts.return_value = [[0.1] * 384]
    mock_embedding_service.embedding_dimension = 384
    mock_embedding_service.get_model_info.return_value = {
        "model_name": "test-model",
        "embedding_dimension": 384,
    }
    
    # Mock RAG service
    mock_rag_service = MagicMock()
    
    app.dependency_overrides[get_db] = override_get_db
    
    # Set mocked services on app state
    app.state.embedding_service = mock_embedding_service
    app.state.rag_service = mock_rag_service
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def mock_embedding_service():
    """Create a mock embedding service."""
    service = MagicMock()
    service.embed_text.return_value = [0.1] * 384
    service.embed_texts.return_value = [[0.1] * 384]
    service.embedding_dimension = 384
    return service


@pytest.fixture
def mock_llm_service():
    """Create a mock LLM service."""
    import asyncio
    
    service = MagicMock()
    
    async def mock_generate(*args, **kwargs):
        return "This is a test response from the LLM."
    
    async def mock_stream(*args, **kwargs):
        for word in ["This ", "is ", "a ", "test ", "response."]:
            yield word
    
    service.generate = mock_generate
    service.generate_stream = mock_stream
    service.model_name = "test-model"
    service.use_local = True
    
    return service


@pytest.fixture
def mock_vector_store():
    """Create a mock vector store."""
    store = MagicMock()
    store.count.return_value = 10
    store.query_with_scores.return_value = [
        ("Test document content", 0.9, {"document_id": "test-id", "title": "Test Doc"}),
    ]
    store.add_documents.return_value = ["doc-1", "doc-2"]
    store.get_collection_info.return_value = {
        "name": "test-collection",
        "count": 10,
    }
    return store


@pytest.fixture
def sample_pdf_content():
    """Sample PDF text content for testing."""
    return """
    John Doe
    Software Engineer
    
    Summary
    Experienced software engineer with expertise in Python, 
    Machine Learning, and Full-Stack Development.
    
    Technical Skills
    - Python, FastAPI, Django
    - Machine Learning, NLP, LLMs
    - React, TypeScript, Next.js
    - PostgreSQL, Redis, ChromaDB
    - Docker, Kubernetes, AWS
    
    Experience
    Senior Software Engineer at Tech Company (2020-Present)
    - Developed RAG systems for document retrieval
    - Built production ML pipelines
    - Led team of 5 engineers
    
    Education
    M.S. Computer Science, University (2018)
    B.S. Computer Science, University (2016)
    
    Certifications
    - AWS Solutions Architect
    - Google Cloud ML Engineer
    """


@pytest.fixture
def sample_chunks(sample_pdf_content):
    """Sample text chunks for testing."""
    return [
        {
            "content": "John Doe\nSoftware Engineer\n\nSummary\nExperienced software engineer with expertise in Python, Machine Learning, and Full-Stack Development.",
            "chunk_index": 0,
            "metadata": {"page": 1},
        },
        {
            "content": "Technical Skills\n- Python, FastAPI, Django\n- Machine Learning, NLP, LLMs\n- React, TypeScript, Next.js",
            "chunk_index": 1,
            "metadata": {"page": 1},
        },
        {
            "content": "Experience\nSenior Software Engineer at Tech Company (2020-Present)\n- Developed RAG systems\n- Built ML pipelines",
            "chunk_index": 2,
            "metadata": {"page": 1},
        },
    ]


@pytest.fixture
def sample_chat_request():
    """Sample chat request for testing."""
    return {
        "message": "What are the main technical skills?",
        "include_sources": True,
        "top_k": 5,
        "temperature": 0.7,
    }
