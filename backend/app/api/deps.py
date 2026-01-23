"""
FastAPI dependency injection utilities.

Provides common dependencies for API endpoints including
database sessions, services, and authentication.
"""

from typing import Generator, Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.core.security import validate_api_key
from app.db.session import SessionLocal
from app.db.vector_store import VectorStore, get_vector_store
from app.services.embedding_service import EmbeddingService
from app.services.evaluation_service import EvaluationService, get_evaluation_service
from app.services.llm_service import LLMService
from app.services.rag_service import RAGService

logger = get_logger(__name__)

# API Key header for optional authentication
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def get_db() -> Generator[Session, None, None]:
    """
    Database session dependency.
    
    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_embedding_service(request: Request) -> EmbeddingService:
    """
    Get embedding service from application state.
    
    Args:
        request: FastAPI request object
        
    Returns:
        EmbeddingService: Embedding service instance
    """
    if not hasattr(request.app.state, "embedding_service"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Embedding service not initialized",
        )
    return request.app.state.embedding_service


def get_rag_service(request: Request) -> RAGService:
    """
    Get RAG service from application state.
    
    Args:
        request: FastAPI request object
        
    Returns:
        RAGService: RAG service instance
    """
    if not hasattr(request.app.state, "rag_service"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="RAG service not initialized",
        )
    return request.app.state.rag_service


def get_llm_service(request: Request) -> LLMService:
    """
    Get LLM service.
    
    Args:
        request: FastAPI request object
        
    Returns:
        LLMService: LLM service instance
    """
    if hasattr(request.app.state, "rag_service"):
        return request.app.state.rag_service.llm_service
    
    from app.services.llm_service import get_llm_service as _get_llm
    return _get_llm()


def get_vector_store_dep() -> VectorStore:
    """
    Get vector store dependency.
    
    Returns:
        VectorStore: ChromaDB vector store instance
    """
    return get_vector_store()


def get_evaluation_service_dep() -> EvaluationService:
    """
    Get evaluation service dependency.
    
    Returns:
        EvaluationService: Evaluation service instance
    """
    return get_evaluation_service()


async def verify_api_key(
    api_key: Optional[str] = Depends(api_key_header),
) -> Optional[str]:
    """
    Verify API key if provided.
    
    This is an optional authentication dependency.
    If no API key is provided, the request proceeds.
    If an invalid API key is provided, the request is rejected.
    
    Args:
        api_key: API key from header
        
    Returns:
        Optional[str]: Validated API key or None
        
    Raises:
        HTTPException: If API key is invalid
    """
    if api_key is None:
        # No API key provided, allow request (public endpoint)
        return None
    
    if not validate_api_key(api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    return api_key


async def require_api_key(
    api_key: Optional[str] = Depends(api_key_header),
) -> str:
    """
    Require valid API key for protected endpoints.
    
    Args:
        api_key: API key from header
        
    Returns:
        str: Validated API key
        
    Raises:
        HTTPException: If API key is missing or invalid
    """
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    if not validate_api_key(api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    return api_key


class RateLimiter:
    """
    Simple rate limiter for API endpoints.
    
    Note: For production, use Redis-based rate limiting.
    """

    def __init__(self, requests_per_minute: int = 60) -> None:
        """
        Initialize rate limiter.
        
        Args:
            requests_per_minute: Maximum requests per minute
        """
        self.requests_per_minute = requests_per_minute
        self._requests: dict = {}

    async def __call__(self, request: Request) -> None:
        """
        Check rate limit for request.
        
        Args:
            request: FastAPI request
            
        Raises:
            HTTPException: If rate limit exceeded
        """
        import time
        
        client_ip = request.client.host if request.client else "unknown"
        current_time = time.time()
        minute_key = f"{client_ip}:{int(current_time // 60)}"
        
        if minute_key not in self._requests:
            self._requests[minute_key] = 0
            # Clean old entries
            self._cleanup(current_time)
        
        self._requests[minute_key] += 1
        
        if self._requests[minute_key] > self.requests_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
            )

    def _cleanup(self, current_time: float) -> None:
        """Remove old rate limit entries."""
        current_minute = int(current_time // 60)
        self._requests = {
            k: v for k, v in self._requests.items()
            if int(k.split(":")[1]) >= current_minute - 1
        }


# Default rate limiter instance
rate_limiter = RateLimiter(requests_per_minute=settings.RATE_LIMIT_REQUESTS)
