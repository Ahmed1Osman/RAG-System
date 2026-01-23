"""
FastAPI application entry point.

This module initializes the FastAPI application with all middleware,
routers, and event handlers for the RAG Portfolio API.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import get_logger, setup_logging

# Setup logging
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan handler for startup and shutdown events.
    
    Initializes connections and services on startup,
    and cleans up resources on shutdown.
    """
    # Startup
    logger.info("Starting RAG Portfolio API...")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug mode: {settings.DEBUG}")
    
    # Initialize services
    try:
        # Import services here to avoid circular imports
        from app.services.embedding_service import EmbeddingService
        from app.services.rag_service import RAGService
        
        # Initialize embedding service (loads model)
        logger.info("Initializing embedding service...")
        embedding_service = EmbeddingService()
        app.state.embedding_service = embedding_service
        
        # Initialize RAG service
        logger.info("Initializing RAG service...")
        rag_service = RAGService(embedding_service=embedding_service)
        app.state.rag_service = rag_service
        
        logger.info("All services initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down RAG Portfolio API...")
    
    # Cleanup resources
    try:
        if hasattr(app.state, "rag_service"):
            await app.state.rag_service.close()
        logger.info("Cleanup completed")
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")


def create_application() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        FastAPI: Configured application instance
    """
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="""
        ## RAG Portfolio API
        
        A production-ready RAG (Retrieval-Augmented Generation) system
        that answers questions about professional background using
        document retrieval and language models.
        
        ### Features
        - 📄 PDF document ingestion and processing
        - 🔍 Semantic search with embeddings
        - 💬 Context-aware chat responses
        - 📊 Performance metrics and evaluation
        - 🔄 Automated data pipelines
        
        ### Tech Stack
        - FastAPI + LangChain
        - ChromaDB for vector storage
        - Sentence Transformers for embeddings
        - OpenAI GPT-4o-mini / Ollama for generation
        """,
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include API router
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    
    # Prometheus metrics instrumentation
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")
    
    return app


# Create application instance
app = create_application()


@app.get("/", tags=["Root"])
async def root() -> dict:
    """Root endpoint with API information."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """
    Health check endpoint.
    
    Returns:
        dict: Health status of the application
    """
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/health/ready", tags=["Health"])
async def readiness_check(request: Request) -> dict:
    """
    Readiness check endpoint.
    
    Verifies all services are ready to handle requests.
    
    Returns:
        dict: Readiness status with service details
    """
    services_status = {
        "embedding_service": hasattr(request.app.state, "embedding_service"),
        "rag_service": hasattr(request.app.state, "rag_service"),
    }
    
    all_ready = all(services_status.values())
    
    return {
        "ready": all_ready,
        "services": services_status,
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Global exception handler for unhandled errors.
    
    Args:
        request: FastAPI request
        exc: Exception that was raised
        
    Returns:
        JSONResponse: Error response
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An internal server error occurred",
            "type": type(exc).__name__,
        },
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.BACKEND_HOST,
        port=settings.BACKEND_PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
