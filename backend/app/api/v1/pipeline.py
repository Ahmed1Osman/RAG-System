"""
Pipeline management API endpoints.

Provides endpoints for monitoring and controlling
data processing pipelines (Airflow DAGs).
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_embedding_service, get_vector_store_dep
from app.core.config import settings
from app.core.logging import get_logger
from app.db import models
from app.db.vector_store import VectorStore
from app.schemas.metrics import PipelineRunListResponse, PipelineRunResponse, PipelineStatus
from app.services.embedding_service import EmbeddingService

logger = get_logger(__name__)
router = APIRouter(prefix="/pipeline", tags=["Pipeline"])


@router.get("/status", response_model=PipelineStatus)
async def get_pipeline_status(
    db: Session = Depends(get_db),
) -> PipelineStatus:
    """
    Get overall pipeline status.
    
    Returns status of all pipelines (ingestion, embedding, evaluation).
    
    Args:
        db: Database session
        
    Returns:
        PipelineStatus: Status of all pipelines
    """
    # Get latest run for each pipeline
    pipelines = ["ingestion", "embedding", "evaluation"]
    status_dict = {}
    
    for pipeline_name in pipelines:
        latest_run = (
            db.query(models.PipelineRun)
            .filter(models.PipelineRun.pipeline_name == pipeline_name)
            .order_by(models.PipelineRun.created_at.desc())
            .first()
        )
        
        if latest_run:
            status_dict[pipeline_name] = {
                "last_run_id": str(latest_run.id),
                "last_run_status": latest_run.status,
                "last_run_time": latest_run.created_at.isoformat(),
                "documents_processed": latest_run.documents_processed,
            }
        else:
            status_dict[pipeline_name] = {
                "last_run_id": None,
                "last_run_status": "never_run",
                "last_run_time": None,
            }
    
    # Get last run overall
    last_run = (
        db.query(models.PipelineRun)
        .order_by(models.PipelineRun.created_at.desc())
        .first()
    )
    
    last_run_response = None
    if last_run:
        last_run_response = PipelineRunResponse(
            id=last_run.id,
            pipeline_name=last_run.pipeline_name,
            status=last_run.status,
            started_at=last_run.started_at,
            completed_at=last_run.completed_at,
            duration_seconds=last_run.duration_seconds,
            documents_processed=last_run.documents_processed,
            chunks_created=last_run.chunks_created,
            embeddings_generated=last_run.embeddings_generated,
            error=last_run.error,
            metadata=None,  # Skip metadata for now
            created_at=last_run.created_at,
        )
    
    return PipelineStatus(
        ingestion=status_dict.get("ingestion", {}),
        embedding=status_dict.get("embedding", {}),
        evaluation=status_dict.get("evaluation", {}),
        last_run=last_run_response,
    )


@router.get("/runs", response_model=PipelineRunListResponse)
async def list_pipeline_runs(
    pipeline_name: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
) -> PipelineRunListResponse:
    """
    List pipeline runs with optional filtering.
    
    Args:
        pipeline_name: Filter by pipeline name
        status: Filter by status
        skip: Number of runs to skip
        limit: Maximum runs to return
        db: Database session
        
    Returns:
        PipelineRunListResponse: List of pipeline runs
    """
    query = db.query(models.PipelineRun)
    
    if pipeline_name:
        query = query.filter(models.PipelineRun.pipeline_name == pipeline_name)
    
    if status:
        query = query.filter(models.PipelineRun.status == status)
    
    total = query.count()
    
    runs = (
        query
        .order_by(models.PipelineRun.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    
    return PipelineRunListResponse(
        runs=[
            PipelineRunResponse(
                id=run.id,
                pipeline_name=run.pipeline_name,
                status=run.status,
                started_at=run.started_at,
                completed_at=run.completed_at,
                duration_seconds=run.duration_seconds,
                documents_processed=run.documents_processed,
                chunks_created=run.chunks_created,
                embeddings_generated=run.embeddings_generated,
                error=run.error,
                metadata=None,  # Skip metadata for now  
                created_at=run.created_at,
            )
            for run in runs
        ],
        total_count=total_count,
    )


@router.get("/runs/{run_id}", response_model=PipelineRunResponse)
async def get_pipeline_run(
    run_id: UUID,
    db: Session = Depends(get_db),
) -> PipelineRunResponse:
    """
    Get a specific pipeline run.
    
    Args:
        run_id: Pipeline run UUID
        db: Database session
        
    Returns:
        PipelineRunResponse: Pipeline run details
    """
    run = db.query(models.PipelineRun).filter(
        models.PipelineRun.id == run_id
    ).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pipeline run not found",
        )
    
    return PipelineRunResponse(
        id=run.id,
        pipeline_name=run.pipeline_name,
        status=run.status,
        started_at=run.started_at,
        completed_at=run.completed_at,
        duration_seconds=run.duration_seconds,
        documents_processed=run.documents_processed,
        chunks_created=run.chunks_created,
        embeddings_generated=run.embeddings_generated,
        error=run.error,
        metadata=None,  # Skip metadata for now
        created_at=run.created_at,
    )


@router.post("/trigger/ingestion", response_model=PipelineRunResponse)
async def trigger_ingestion_pipeline(
    db: Session = Depends(get_db),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: VectorStore = Depends(get_vector_store_dep),
) -> PipelineRunResponse:
    """
    Trigger the document ingestion pipeline manually.
    
    Processes all unprocessed documents in the raw data directory.
    
    Args:
        db: Database session
        embedding_service: Embedding service
        vector_store: Vector store
        
    Returns:
        PipelineRunResponse: Pipeline run result
    """
    import os
    import time
    from pathlib import Path
    
    from app.utils.pdf_processor import PDFProcessor
    from app.utils.text_splitter import TextSplitter
    
    run_id = uuid4()
    start_time = time.time()
    
    # Create pipeline run record
    pipeline_run = models.PipelineRun(
        id=run_id,
        pipeline_name="ingestion",
        status="running",
        started_at=datetime.utcnow(),
    )
    db.add(pipeline_run)
    db.commit()
    
    try:
        # Get unprocessed documents
        raw_dir = Path(settings.RAW_DATA_DIR)
        
        if not raw_dir.exists():
            raw_dir.mkdir(parents=True, exist_ok=True)
        
        pdf_files = list(raw_dir.glob("*.pdf"))
        
        # Filter out already processed files
        processed_files = {
            doc.filename for doc in 
            db.query(models.Document).filter(models.Document.is_processed == True).all()
        }
        
        new_files = [f for f in pdf_files if f.name not in processed_files]
        
        documents_processed = 0
        chunks_created = 0
        embeddings_generated = 0
        
        pdf_processor = PDFProcessor()
        text_splitter = TextSplitter()
        
        for pdf_path in new_files:
            try:
                # Check if document already exists
                existing = db.query(models.Document).filter(
                    models.Document.filename == pdf_path.name
                ).first()
                
                if existing and existing.is_processed:
                    continue
                
                # Process PDF
                pdf_doc = pdf_processor.process_file(str(pdf_path))
                
                # Create or update document record
                if existing:
                    doc_id = existing.id
                    existing.title = pdf_doc.title
                    existing.author = pdf_doc.author
                    existing.num_pages = pdf_doc.num_pages
                    existing.metadata = pdf_doc.metadata
                else:
                    doc_id = uuid4()
                    db_document = models.Document(
                        id=doc_id,
                        filename=pdf_path.name,
                        file_path=str(pdf_path),
                        file_size=pdf_path.stat().st_size,
                        title=pdf_doc.title,
                        author=pdf_doc.author,
                        num_pages=pdf_doc.num_pages,
                        metadata=pdf_doc.metadata,
                    )
                    db.add(db_document)
                
                # Split into chunks
                chunks = text_splitter.split_by_page([
                    {"text": page.text, "page_number": page.page_number}
                    for page in pdf_doc.pages
                ])
                
                if not chunks:
                    continue
                
                # Generate embeddings
                chunk_texts = [chunk.content for chunk in chunks]
                embeddings = embedding_service.embed_texts(chunk_texts)
                
                # Store chunks and embeddings
                chunk_ids = []
                metadatas = []
                
                for chunk in chunks:
                    chunk_id = str(uuid4())
                    chunk_ids.append(chunk_id)
                    
                    metadata = {
                        "document_id": str(doc_id),
                        "filename": pdf_path.name,
                        "title": pdf_doc.title or "Untitled",
                        "page": chunk.metadata.get("page") or 1,
                        "chunk_index": chunk.chunk_index,
                    }
                    metadatas.append(metadata)
                    
                    db_chunk = models.DocumentChunk(
                        document_id=doc_id,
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
                if existing:
                    existing.is_processed = True
                else:
                    db_document.is_processed = True
                
                documents_processed += 1
                chunks_created += len(chunks)
                embeddings_generated += len(embeddings)
                
                db.commit()
                
            except Exception as e:
                logger.error(f"Error processing {pdf_path}: {e}")
                continue
        
        # Update pipeline run
        end_time = time.time()
        pipeline_run.status = "completed"
        pipeline_run.completed_at = datetime.utcnow()
        pipeline_run.duration_seconds = end_time - start_time
        pipeline_run.documents_processed = documents_processed
        pipeline_run.chunks_created = chunks_created
        pipeline_run.embeddings_generated = embeddings_generated
        db.commit()
        
        logger.info(
            f"Ingestion pipeline completed: {documents_processed} docs, "
            f"{chunks_created} chunks, {embeddings_generated} embeddings"
        )
        
    except Exception as e:
        pipeline_run.status = "failed"
        pipeline_run.error = str(e)
        pipeline_run.completed_at = datetime.utcnow()
        db.commit()
        
        logger.error(f"Ingestion pipeline failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Pipeline failed: {str(e)}",
        )
    
    db.refresh(pipeline_run)
    
    return PipelineRunResponse(
        id=pipeline_run.id,
        pipeline_name=pipeline_run.pipeline_name,
        status=pipeline_run.status,
        started_at=pipeline_run.started_at,
        completed_at=pipeline_run.completed_at,
        duration_seconds=pipeline_run.duration_seconds,
        documents_processed=pipeline_run.documents_processed,
        chunks_created=pipeline_run.chunks_created,
        embeddings_generated=pipeline_run.embeddings_generated,
        error=pipeline_run.error,
        metadata=None,  # Skip metadata for now
        created_at=pipeline_run.created_at,
    )


@router.post("/trigger/reindex")
async def trigger_reindex(
    db: Session = Depends(get_db),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: VectorStore = Depends(get_vector_store_dep),
) -> dict:
    """
    Trigger a complete reindex of all documents.
    
    This will:
    1. Clear the vector store
    2. Regenerate embeddings for all documents
    3. Rebuild the index
    
    Args:
        db: Database session
        embedding_service: Embedding service
        vector_store: Vector store
        
    Returns:
        dict: Reindex status
    """
    logger.info("Starting complete reindex...")
    
    # Reset vector store
    vector_store.reset()
    
    # Mark all documents as unprocessed
    db.query(models.Document).update({models.Document.is_processed: False})
    db.query(models.DocumentChunk).delete()
    db.commit()
    
    # Trigger ingestion
    result = await trigger_ingestion_pipeline(db, embedding_service, vector_store)
    
    return {
        "message": "Reindex completed",
        "documents_processed": result.documents_processed,
        "chunks_created": result.chunks_created,
        "embeddings_generated": result.embeddings_generated,
    }
