"""
Upload-related Pydantic schemas
"""

from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional


class UploadStatus(str, Enum):
    """Upload status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class UploadResponse(BaseModel):
    """Response schema for file upload"""
    upload_id: str = Field(..., description="Unique upload identifier")
    filename: str = Field(..., description="Original filename")
    file_path: str = Field(..., description="Path where file is stored")
    file_size: int = Field(..., description="File size in bytes")
    status: UploadStatus = Field(..., description="Upload status")
    message: str = Field(..., description="Status message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "upload_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                "filename": "resume.pdf",
                "file_path": "/app/data/uploads/20260123_120000_a1b2c3d4_resume.pdf",
                "file_size": 245678,
                "status": "pending",
                "message": "File uploaded successfully. Airflow will process it within 5 minutes."
            }
        }
