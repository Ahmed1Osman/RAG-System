"""
File Upload API Endpoints

Handles file uploads and triggers Airflow DAG for processing.
"""

from fastapi import APIRouter, File, UploadFile, HTTPException, Depends
from pathlib import Path
from typing import List
import shutil
from datetime import datetime
from uuid import uuid4

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.upload import UploadResponse, UploadStatus

logger = get_logger(__name__)

router = APIRouter(prefix="/upload", tags=["upload"])

# Upload directory configuration
UPLOAD_DIR = Path(settings.DATA_DIR) / "uploads"
PROCESSED_DIR = Path(settings.DATA_DIR) / "processed"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/file", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(..., description="PDF file to upload")
):
    """
    Upload a PDF file for processing.
    
    The file will be saved to the uploads directory where Airflow
    will automatically pick it up and process it through the ingestion pipeline.
    
    **Process:**
    1. File is uploaded to /app/data/uploads/
    2. Airflow DAG detects new file (runs every 5 minutes)
    3. DAG processes file through RAG pipeline
    4. File is moved to /app/data/processed/ after successful processing
    
    **Returns:**
    - upload_id: Unique identifier for this upload
    - filename: Original filename
    - file_path: Path where file is saved
    - status: Upload status
    - message: Status message
    """
    
    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )
    
    try:
        # Generate unique filename to avoid conflicts
        upload_id = str(uuid4())
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_filename = f"{timestamp}_{upload_id[:8]}_{file.filename}"
        file_path = UPLOAD_DIR / safe_filename
        
        # Save uploaded file
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        file_size = file_path.stat().st_size
        
        logger.info(
            f"File uploaded successfully",
            extra={
                "upload_id": upload_id,
                "uploaded_filename": file.filename,
                "file_path": str(file_path),
                "file_size": file_size
            }
        )
        
        return UploadResponse(
            upload_id=upload_id,
            filename=file.filename,
            file_path=str(file_path),
            file_size=file_size,
            status=UploadStatus.PENDING,
            message="File uploaded successfully. Airflow will process it within 5 minutes."
        )
        
    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload file: {str(e)}"
        )


@router.post("/batch", response_model=List[UploadResponse])
async def upload_multiple_files(
    files: List[UploadFile] = File(..., description="Multiple PDF files to upload")
):
    """
    Upload multiple PDF files at once.
    
    All files will be processed by the Airflow pipeline.
    """
    
    if len(files) > 10:
        raise HTTPException(
            status_code=400,
            detail="Maximum 10 files can be uploaded at once"
        )
    
    results = []
    
    for file in files:
        try:
            result = await upload_file(file)
            results.append(result)
        except HTTPException as e:
            # Continue with other files even if one fails
            results.append(
                UploadResponse(
                    upload_id=str(uuid4()),
                    filename=file.filename,
                    file_path="",
                    file_size=0,
                    status=UploadStatus.FAILED,
                    message=str(e.detail)
                )
            )
    
    return results


@router.get("/status")
async def get_upload_status():
    """
    Get current upload queue status.
    
    Returns information about pending and processed files.
    """
    
    upload_dir = UPLOAD_DIR
    processed_dir = PROCESSED_DIR
    
    pending_files = list(upload_dir.glob("*.pdf")) if upload_dir.exists() else []
    processed_files = list(processed_dir.glob("*.pdf")) if processed_dir.exists() else []
    
    return {
        "pending_count": len(pending_files),
        "processed_count": len(processed_files),
        "pending_files": [f.name for f in pending_files],
        "last_processed": processed_files[-1].name if processed_files else None,
        "message": f"{len(pending_files)} files waiting for processing"
    }
