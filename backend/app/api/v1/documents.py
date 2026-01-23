"""
Document management API endpoints.

Provides endpoints for uploading, processing, and managing
PDF documents in the RAG system.
"""

import os
import shutil
from pathlib import Path
from typing import List, Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_embedding_service, get_rag_service, get_vector_store_dep
from app.core.config import settings
from app.core.logging import get_logger
from app.db import models
from app.db.vector_store import VectorStore
from app.schemas.document import (
    BulkUploadResponse,
    DocumentChunkResponse,
    DocumentListResponse,
    DocumentProcessingStatus,
    DocumentResponse,
    DocumentUpdate,
    DocumentUploadResponse,
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from app.services.embedding_service import EmbeddingService
from app.services.rag_service import RAGService
from app.utils.pdf_processor import PDFProcessor
from app.utils.text_splitter import TextSplitter

logger = get_logger(__name__)
router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: VectorStore = Depends(get_vector_store_dep),
) -> DocumentUploadResponse:
    """
    Upload and process a PDF document.
    
    This endpoint:
    1. Saves the uploaded file
    2. Extracts text from the PDF
    3. Splits text into chunks
    4. Generates embeddings
    5. Stores in vector database
    
    Args:
        file: Uploaded PDF file
        db: Database session
        embedding_service: Embedding service
        vector_store: Vector store
        
    Returns:
        DocumentUploadResponse: Upload status and document ID
    """
    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported",
        )
    
    # Create upload directory if needed
    upload_dir = Path(settings.RAW_DATA_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename
    doc_id = uuid4()
    file_extension = Path(file.filename).suffix
    safe_filename = f"{doc_id}{file_extension}"
    file_path = upload_dir / safe_filename
    
    try:
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        file_size = file_path.stat().st_size
        
        # Create database record
        db_document = models.Document(
            id=doc_id,
            filename=file.filename,
            file_path=str(file_path),
            file_size=file_size,
            content_type="application/pdf",
            is_processed=False,
        )
        db.add(db_document)
        db.commit()
        
        # Process document in background (or sync for MVP)
        await process_document(
            document_id=doc_id,
            db=db,
            embedding_service=embedding_service,
            vector_store=vector_store,
        )
        
        return DocumentUploadResponse(
            id=doc_id,
            filename=file.filename,
            message="Document uploaded and processed successfully",
            is_processing=False,
        )
        
    except Exception as e:
        # Cleanup on error
        if file_path.exists():
            file_path.unlink()
        
        logger.error(f"Error uploading document: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing document: {str(e)}",
        )


async def process_document(
    document_id: UUID,
    db: Session,
    embedding_service: EmbeddingService,
    vector_store: VectorStore,
) -> None:
    """
    Process a document: extract text, chunk, embed, and store.
    
    Args:
        document_id: Document UUID
        db: Database session
        embedding_service: Embedding service
        vector_store: Vector store
    """
    document = db.query(models.Document).filter(
        models.Document.id == document_id
    ).first()
    
    if not document:
        raise ValueError(f"Document not found: {document_id}")
    
    try:
        # Extract text from PDF
        pdf_processor = PDFProcessor()
        pdf_doc = pdf_processor.process_file(document.file_path)
        
        # Update document metadata
        document.title = pdf_doc.title or document.filename
        document.author = pdf_doc.author
        document.num_pages = pdf_doc.num_pages
        document.metadata = pdf_doc.metadata
        
        # Split text into chunks
        text_splitter = TextSplitter()
        chunks = text_splitter.split_by_page([
            {"text": page.text, "page_number": page.page_number}
            for page in pdf_doc.pages
        ])
        
        if not chunks:
            document.is_processed = True
            document.processing_error = "No text content extracted"
            db.commit()
            return
        
        # Generate embeddings
        chunk_texts = [chunk.content for chunk in chunks]
        embeddings = embedding_service.embed_texts(chunk_texts)
        
        # Prepare metadata for each chunk
        metadatas = []
        chunk_ids = []
        
        for chunk in chunks:
            chunk_id = str(uuid4())
            chunk_ids.append(chunk_id)
            
            metadata = {
                "document_id": str(document_id),
                "filename": document.filename,
                "title": document.title,
                "page": chunk.metadata.get("page"),
                "chunk_index": chunk.chunk_index,
            }
            metadatas.append(metadata)
            
            # Store chunk in database
            db_chunk = models.DocumentChunk(
                document_id=document_id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                start_page=chunk.metadata.get("page"),
                embedding_id=chunk_id,
                metadata=metadata,
            )
            db.add(db_chunk)
        
        # Add to vector store
        vector_store.add_documents(
            documents=chunk_texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=chunk_ids,
        )
        
        # Mark as processed
        document.is_processed = True
        db.commit()
        
        logger.info(
            f"Processed document {document_id}: "
            f"{len(chunks)} chunks, {pdf_doc.num_pages} pages"
        )
        
    except Exception as e:
        document.processing_error = str(e)
        db.commit()
        logger.error(f"Error processing document {document_id}: {e}")
        raise


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    skip: int = 0,
    limit: int = 50,
    processed_only: bool = False,
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    """
    List all documents.
    
    Args:
        skip: Number of documents to skip
        limit: Maximum documents to return
        processed_only: Only return processed documents
        db: Database session
        
    Returns:
        DocumentListResponse: List of documents
    """
    query = db.query(models.Document)
    
    if processed_only:
        query = query.filter(models.Document.is_processed == True)
    
    total = query.count()
    processed_count = db.query(models.Document).filter(
        models.Document.is_processed == True
    ).count()
    
    documents = (
        query
        .order_by(models.Document.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    
    doc_responses = []
    for doc in documents:
        chunk_count = db.query(models.DocumentChunk).filter(
            models.DocumentChunk.document_id == doc.id
        ).count()
        
        doc_responses.append(DocumentResponse(
            id=doc.id,
            filename=doc.filename,
            file_path=doc.file_path,
            file_size=doc.file_size,
            content_type=doc.content_type,
            title=doc.title,
            author=doc.author,
            num_pages=doc.num_pages,
            is_processed=doc.is_processed,
            processing_error=doc.processing_error,
            chunk_count=chunk_count,
            metadata=doc.metadata,
            created_at=doc.created_at,
            updated_at=doc.updated_at,
        ))
    
    return DocumentListResponse(
        documents=doc_responses,
        total_count=total,
        processed_count=processed_count,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """
    Get a specific document.
    
    Args:
        document_id: Document UUID
        db: Database session
        
    Returns:
        DocumentResponse: Document details
    """
    document = db.query(models.Document).filter(
        models.Document.id == document_id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    
    chunk_count = db.query(models.DocumentChunk).filter(
        models.DocumentChunk.document_id == document_id
    ).count()
    
    return DocumentResponse(
        id=document.id,
        filename=document.filename,
        file_path=document.file_path,
        file_size=document.file_size,
        content_type=document.content_type,
        title=document.title,
        author=document.author,
        num_pages=document.num_pages,
        is_processed=document.is_processed,
        processing_error=document.processing_error,
        chunk_count=chunk_count,
        metadata=document.metadata,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


@router.delete("/{document_id}")
async def delete_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    vector_store: VectorStore = Depends(get_vector_store_dep),
) -> dict:
    """
    Delete a document and its chunks.
    
    Args:
        document_id: Document UUID
        db: Database session
        vector_store: Vector store
        
    Returns:
        dict: Deletion confirmation
    """
    document = db.query(models.Document).filter(
        models.Document.id == document_id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    
    # Get chunk IDs for vector store deletion
    chunks = db.query(models.DocumentChunk).filter(
        models.DocumentChunk.document_id == document_id
    ).all()
    
    chunk_ids = [chunk.embedding_id for chunk in chunks if chunk.embedding_id]
    
    # Delete from vector store
    if chunk_ids:
        vector_store.delete(ids=chunk_ids)
    
    # Delete file
    if os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    # Delete from database (cascades to chunks)
    db.delete(document)
    db.commit()
    
    return {"message": "Document deleted successfully"}


@router.post("/search", response_model=SearchResponse)
async def search_documents(
    request: SearchRequest,
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: VectorStore = Depends(get_vector_store_dep),
    db: Session = Depends(get_db),
) -> SearchResponse:
    """
    Search documents using semantic similarity.
    
    Args:
        request: Search request
        embedding_service: Embedding service
        vector_store: Vector store
        db: Database session
        
    Returns:
        SearchResponse: Search results
    """
    import time
    start_time = time.time()
    
    # Generate query embedding
    query_embedding = embedding_service.embed_text(request.query)
    
    # Build filter if document IDs specified
    where_filter = None
    if request.document_ids:
        where_filter = {
            "document_id": {"$in": [str(id) for id in request.document_ids]}
        }
    
    # Search vector store
    results = vector_store.query_with_scores(
        query_embedding=query_embedding,
        n_results=request.top_k,
        score_threshold=request.score_threshold,
    )
    
    # Build response
    search_results = []
    for content, score, metadata in results:
        search_results.append(SearchResult(
            content=content,
            document_id=UUID(metadata.get("document_id")),
            document_title=metadata.get("title"),
            chunk_index=metadata.get("chunk_index", 0),
            similarity_score=round(score, 4),
            metadata=metadata,
        ))
    
    search_time_ms = (time.time() - start_time) * 1000
    
    return SearchResponse(
        query=request.query,
        results=search_results,
        total_results=len(search_results),
        search_time_ms=round(search_time_ms, 2),
    )


@router.get("/{document_id}/chunks", response_model=List[DocumentChunkResponse])
async def get_document_chunks(
    document_id: UUID,
    db: Session = Depends(get_db),
) -> List[DocumentChunkResponse]:
    """
    Get all chunks for a document.
    
    Args:
        document_id: Document UUID
        db: Database session
        
    Returns:
        List[DocumentChunkResponse]: Document chunks
    """
    document = db.query(models.Document).filter(
        models.Document.id == document_id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    
    chunks = (
        db.query(models.DocumentChunk)
        .filter(models.DocumentChunk.document_id == document_id)
        .order_by(models.DocumentChunk.chunk_index)
        .all()
    )
    
    return [
        DocumentChunkResponse(
            id=chunk.id,
            document_id=chunk.document_id,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            start_page=chunk.start_page,
            end_page=chunk.end_page,
            metadata=chunk.metadata,
            created_at=chunk.created_at,
        )
        for chunk in chunks
    ]
