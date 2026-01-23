"""
Main API router that combines all v1 endpoints.
"""

from fastapi import APIRouter

from app.api.v1 import chat, documents, metrics, pipeline, upload

api_router = APIRouter()

# Include all routers
api_router.include_router(chat.router)
api_router.include_router(documents.router)
api_router.include_router(metrics.router)
api_router.include_router(pipeline.router)
api_router.include_router(upload.router)


@api_router.get("/", tags=["API"])
async def api_root() -> dict:
    """API v1 root endpoint."""
    return {
        "version": "v1",
        "endpoints": {
            "chat": "/chat",
            "documents": "/documents",
            "metrics": "/metrics",
            "pipeline": "/pipeline",
        },
    }
