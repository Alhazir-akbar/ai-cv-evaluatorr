"""
Upload API routes for document management.
"""
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List

from app.db.database import get_db
from app.db.models import DocumentType, Document
from app.schemas.document import DocumentUploadResponse, DocumentInfo
from app.services.document_service import DocumentService
from app.document.pdf_parser import PDFParser

router = APIRouter()


@router.post("/upload/cv", response_model=DocumentUploadResponse, status_code=201)
async def upload_cv(
    file: UploadFile = File(..., description="CV document in PDF format"),
    db: Session = Depends(get_db)
):
    """
    Upload a CV document.
    
    - **file**: PDF file containing the CV
    
    Returns document ID and metadata.
    """
    # Save file and create DB record
    document = await DocumentService.save_uploaded_file(
        file=file,
        document_type=DocumentType.CV,
        db=db
    )
    
    # Extract text from PDF (async background task could be used here)
    try:
        parsed_data = PDFParser.extract_text(document.file_path)
        
        # Update document with extracted content
        document.text_content = parsed_data["text_content"]
        document.page_count = parsed_data["page_count"]
        db.commit()
        db.refresh(document)
        
    except Exception as e:
        # Log error but don't fail the upload
        print(f"Warning: Failed to extract text from CV: {e}")
    
    return DocumentUploadResponse(
        document_id=document.id,
        filename=document.filename,
        original_filename=document.original_filename,
        document_type=document.document_type.value,
        file_size=document.file_size,
        created_at=document.created_at
    )


@router.post("/upload/project", response_model=DocumentUploadResponse, status_code=201)
async def upload_project(
    file: UploadFile = File(..., description="Project document in PDF format"),
    db: Session = Depends(get_db)
):
    """
    Upload a project document.
    
    - **file**: PDF file containing the project description
    
    Returns document ID and metadata.
    """
    # Save file and create DB record
    document = await DocumentService.save_uploaded_file(
        file=file,
        document_type=DocumentType.PROJECT,
        db=db
    )
    
    # Extract text from PDF
    try:
        parsed_data = PDFParser.extract_text(document.file_path)
        
        # Update document with extracted content
        document.text_content = parsed_data["text_content"]
        document.page_count = parsed_data["page_count"]
        db.commit()
        db.refresh(document)
        
    except Exception as e:
        print(f"Warning: Failed to extract text from project: {e}")
    
    return DocumentUploadResponse(
        document_id=document.id,
        filename=document.filename,
        original_filename=document.original_filename,
        document_type=document.document_type.value,
        file_size=document.file_size,
        created_at=document.created_at
    )


@router.get("/documents/{document_id}", response_model=DocumentInfo)
def get_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    Get document information by ID.
    
    - **document_id**: Document UUID
    
    Returns complete document information including extracted text.
    """
    document = DocumentService.get_document(document_id, db)
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return DocumentInfo.from_orm(document)


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a document.
    
    - **document_id**: Document UUID
    
    Deletes both the file and database record.
    """
    success = DocumentService.delete_document(document_id, db)
    
    if not success:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return None


@router.get("/documents", response_model=List[DocumentInfo])
def list_documents(
    document_type: DocumentType = Query(None, description="Filter by document type"),
    limit: int = Query(10, ge=1, le=100, description="Number of documents to return"),
    offset: int = Query(0, ge=0, description="Number of documents to skip"),
    db: Session = Depends(get_db)
):
    """
    List all documents with optional filtering.
    
    - **document_type**: Optional filter by type (cv/project/reference)
    - **limit**: Maximum number of results (1-100)
    - **offset**: Number of results to skip for pagination
    
    Returns list of documents.
    """
    query = db.query(Document)
    
    if document_type:
        query = query.filter(Document.document_type == document_type)
    
    documents = query.order_by(Document.created_at.desc()).offset(offset).limit(limit).all()
    
    return [DocumentInfo.from_orm(doc) for doc in documents]
