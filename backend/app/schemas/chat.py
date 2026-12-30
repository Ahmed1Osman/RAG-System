"""
Pydantic schemas for chat-related requests and responses.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class SourceDocument(BaseModel):
    """Schema for source document references."""

    content: str = Field(..., description="Relevant text excerpt from the document")
    document_id: Optional[str] = Field(None, description="Document identifier")
    document_title: Optional[str] = Field(None, description="Document title")
    page_number: Optional[int] = Field(None, description="Page number in the document")
    similarity_score: float = Field(..., description="Similarity score (0-1)")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class ChatRequest(BaseModel):
    """Schema for chat request."""

    message: str = Field(..., min_length=1, max_length=4096, description="User message")
    session_id: Optional[UUID] = Field(None, description="Chat session ID for context")
    include_sources: bool = Field(
        True, description="Whether to include source documents"
    )
    top_k: int = Field(5, ge=1, le=20, description="Number of documents to retrieve")
    temperature: float = Field(0.7, ge=0, le=2, description="LLM temperature")
    model: Optional[str] = Field(
        None, description="Override LLM model for this request"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "message": "What are your main technical skills?",
                "session_id": None,
                "include_sources": True,
                "top_k": 5,
                "temperature": 0.7,
            }
        }


class ChatResponse(BaseModel):
    """Schema for chat response."""

    message: str = Field(..., description="Assistant response")
    session_id: UUID = Field(..., description="Chat session ID")
    message_id: UUID = Field(..., description="Message ID")
    sources: List[SourceDocument] = Field(
        default_factory=list, description="Source documents"
    )
    metrics: Dict[str, Any] = Field(
        default_factory=dict, description="Response metrics"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Based on your resume, your main technical skills include...",
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "message_id": "550e8400-e29b-41d4-a716-446655440001",
                "sources": [
                    {
                        "content": "Technical Skills: Python, FastAPI, Machine Learning...",
                        "document_title": "Resume.pdf",
                        "page_number": 1,
                        "similarity_score": 0.92,
                    }
                ],
                "metrics": {
                    "latency_ms": 1250,
                    "tokens_used": 350,
                    "documents_retrieved": 5,
                },
            }
        }


class MessageBase(BaseModel):
    """Base schema for chat messages."""

    role: str = Field(..., description="Message role (user, assistant, system)")
    content: str = Field(..., description="Message content")


class MessageCreate(MessageBase):
    """Schema for creating a new message."""

    pass


class MessageResponse(MessageBase):
    """Schema for message response."""

    id: UUID
    session_id: UUID
    sources: Optional[List[SourceDocument]] = None
    metrics: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SessionBase(BaseModel):
    """Base schema for chat sessions."""

    title: Optional[str] = Field(None, description="Session title")


class SessionCreate(SessionBase):
    """Schema for creating a new session."""

    pass


class SessionResponse(SessionBase):
    """Schema for session response."""

    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    message_count: int = Field(0, description="Number of messages in session")

    class Config:
        from_attributes = True


class SessionWithMessages(SessionResponse):
    """Schema for session with messages."""

    messages: List[MessageResponse] = Field(default_factory=list)


class ChatHistoryResponse(BaseModel):
    """Schema for chat history response."""

    sessions: List[SessionResponse] = Field(default_factory=list)
    total_count: int = Field(0, description="Total number of sessions")


class StreamToken(BaseModel):
    """Schema for streaming response tokens."""

    token: str = Field(..., description="Generated token")
    is_final: bool = Field(False, description="Whether this is the final token")
    message_id: Optional[UUID] = None
