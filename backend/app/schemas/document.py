"""
Pydantic schemas for document-related requests and responses.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentBase(BaseModel):
    """Base schema for documents."""
    
    filename: str = Field(..., description="Original filename")
    title: Optional[str] = Field(None, description="Document title")
    author: Optional[str] = Field(None, description="Document author")


class DocumentCreate(DocumentBase):
    """Schema for creating a new document."""
    pass


class DocumentUpdate(BaseModel):
    """Schema for updating a document."""
    
    title: Optional[str] = None
    author: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class DocumentResponse(DocumentBase):
    """Schema for document response."""
    
    id: UUID
    file_path: str
    file_size: Optional[int] = None
    content_type: str
    num_pages: Optional[int] = None
    is_processed: bool
    processing_error: Optional[str] = None
    chunk_count: int = Field(0, description="Number of chunks created")
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Schema for document list response."""
    
    documents: List[DocumentResponse] = Field(default_factory=list)
    total_count: int = Field(0, description="Total number of documents")
    processed_count: int = Field(0, description="Number of processed documents")


class DocumentChunkResponse(BaseModel):
    """Schema for document chunk response."""
    
    id: UUID
    document_id: UUID
    chunk_index: int
    content: str
    start_page: Optional[int] = None
    end_page: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class DocumentUploadResponse(BaseModel):
    """Schema for document upload response."""
    
    id: UUID
    filename: str
    message: str = Field(..., description="Upload status message")
    is_processing: bool = Field(True, description="Whether document is being processed")


class DocumentProcessingStatus(BaseModel):
    """Schema for document processing status."""
    
    document_id: UUID
    filename: str
    status: str = Field(..., description="Processing status")
    progress: float = Field(0, ge=0, le=100, description="Processing progress percentage")
    chunks_created: int = Field(0, description="Number of chunks created so far")
    error: Optional[str] = None


class BulkUploadResponse(BaseModel):
    """Schema for bulk upload response."""
    
    total_files: int
    successful_uploads: int
    failed_uploads: int
    documents: List[DocumentUploadResponse] = Field(default_factory=list)
    errors: List[Dict[str, str]] = Field(default_factory=list)


class SearchRequest(BaseModel):
    """Schema for document search request."""
    
    query: str = Field(..., min_length=1, max_length=1000, description="Search query")
    top_k: int = Field(5, ge=1, le=50, description="Number of results")
    score_threshold: float = Field(0.5, ge=0, le=1, description="Minimum similarity score")
    document_ids: Optional[List[UUID]] = Field(None, description="Filter by document IDs")


class SearchResult(BaseModel):
    """Schema for a single search result."""
    
    content: str = Field(..., description="Chunk content")
    document_id: UUID
    document_title: Optional[str] = None
    chunk_index: int
    similarity_score: float
    metadata: Optional[Dict[str, Any]] = None


class SearchResponse(BaseModel):
    """Schema for search response."""
    
    query: str
    results: List[SearchResult] = Field(default_factory=list)
    total_results: int = Field(0)
    search_time_ms: float = Field(0, description="Search time in milliseconds")
