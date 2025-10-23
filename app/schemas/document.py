"""
Pydantic schemas for document operations.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    """Response model for document upload."""
    document_id: str = Field(..., description="Unique document identifier")
    filename: str = Field(..., description="Stored filename")
    original_filename: str = Field(..., description="Original uploaded filename")
    document_type: str = Field(..., description="Document type (cv/project/reference)")
    file_size: int = Field(..., description="File size in bytes")
    created_at: datetime = Field(..., description="Upload timestamp")
    
    class Config:
        from_attributes = True


class DocumentInfo(BaseModel):
    """Detailed document information."""
    id: str
    filename: str
    original_filename: str
    file_path: str
    file_size: int
    document_type: str
    mime_type: str
    text_content: Optional[str] = None
    page_count: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
