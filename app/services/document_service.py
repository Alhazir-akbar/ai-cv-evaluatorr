"""
Document service for handling file uploads and storage.
"""
import os
import uuid
from datetime import datetime
from typing import Optional
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Document, DocumentType


class DocumentService:
    """Service for document operations."""
    
    @staticmethod
    async def save_uploaded_file(
        file: UploadFile,
        document_type: DocumentType,
        db: Session
    ) -> Document:
        """
        Save uploaded file to disk and create database record.
        
        Args:
            file: Uploaded file
            document_type: Type of document (cv/project/reference)
            db: Database session
            
        Returns:
            Document: Created document record
            
        Raises:
            HTTPException: If file validation fails
        """
        # Validate file
        DocumentService._validate_file(file)
        
        # Generate unique ID and filename
        doc_id = str(uuid.uuid4())
        file_extension = os.path.splitext(file.filename)[1]
        stored_filename = f"{doc_id}{file_extension}"
        
        # Determine storage path based on document type
        if document_type == DocumentType.REFERENCE:
            storage_dir = settings.REFERENCE_DOCS_DIR
        else:
            storage_dir = settings.UPLOAD_DIR
        
        # Ensure directory exists
        os.makedirs(storage_dir, exist_ok=True)
        
        # Full file path
        file_path = os.path.join(storage_dir, stored_filename)
        
        # Save file to disk
        try:
            contents = await file.read()
            with open(file_path, "wb") as f:
                f.write(contents)
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to save file: {str(e)}"
            )
        
        # Create database record
        document = Document(
            id=doc_id,
            filename=stored_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=len(contents),
            document_type=document_type,
            mime_type=file.content_type or "application/pdf",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.add(document)
        db.commit()
        db.refresh(document)
        
        return document
    
    @staticmethod
    def _validate_file(file: UploadFile) -> None:
        """
        Validate uploaded file.
        
        Args:
            file: Uploaded file
            
        Raises:
            HTTPException: If validation fails
        """
        # Check file extension
        file_extension = os.path.splitext(file.filename)[1].lower()
        if file_extension not in settings.ALLOWED_FILE_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"File type {file_extension} not allowed. Allowed types: {settings.ALLOWED_FILE_TYPES}"
            )
        
        # Check MIME type
        if file.content_type and not file.content_type.startswith("application/pdf"):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid MIME type: {file.content_type}. Expected: application/pdf"
            )
    
    @staticmethod
    def get_document(document_id: str, db: Session) -> Optional[Document]:
        """
        Get document by ID.
        
        Args:
            document_id: Document ID
            db: Database session
            
        Returns:
            Document or None
        """
        return db.query(Document).filter(Document.id == document_id).first()
    
    @staticmethod
    def delete_document(document_id: str, db: Session) -> bool:
        """
        Delete document from database and disk.
        
        Args:
            document_id: Document ID
            db: Database session
            
        Returns:
            bool: True if deleted successfully
        """
        document = DocumentService.get_document(document_id, db)
        if not document:
            return False
        
        # Delete file from disk
        try:
            if os.path.exists(document.file_path):
                os.remove(document.file_path)
        except Exception as e:
            print(f"Warning: Failed to delete file {document.file_path}: {e}")
        
        # Delete from database
        db.delete(document)
        db.commit()
        
        return True
